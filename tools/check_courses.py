#!/usr/bin/env python3
"""Check every course before it goes public. Standard library only, except --run.

    python tools/check_courses.py              # files, notebooks, links and data
    python tools/check_courses.py --run        # also run every notebook top to bottom
    python tools/check_courses.py --template --run
                                               # build a scratch course and lesson from
                                               # templates/ and check and run that too

--run needs the course's requirements.txt and requirements-dev.txt installed.
Each notebook runs in a fresh kernel from its own folder, so it can't lean on
hidden state, earlier runs or files that aren't in the repository.

The checks, for each course in courses/:

1. The course has README.md, requirements.txt and data/SOURCES.md; each lesson
   in lessons/ has README.md, lesson.ipynb, practice.ipynb and solutions.ipynb.
2. Each notebook is valid nbformat 4 (against the official schema when nbformat
   is installed), with every output and execution count cleared.
3. Its first cell has an Open in Colab badge whose URL is built from
   course-config.json and the notebook's real path, and its setup cell names
   the same repository, branch and folder.
4. No cell names a home folder or a Google Drive path, mounts Drive, or holds
   something that looks like a key or token.
5. Every file in data/ is listed in data/SOURCES.md with a matching SHA-256 and
   is under the size limit.
6. article.qmd, where there is one, has front matter with a title, a dek of
   120 characters or fewer, a date and a status of draft or published.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import coursekit  # noqa: E402
import new_course  # noqa: E402

COURSE_FILES = ("README.md", "requirements.txt", "data/SOURCES.md")
LESSON_FILES = ("README.md", "lesson.ipynb", "practice.ipynb", "solutions.ipynb")
HOME_PATH = re.compile(r"(/Users/[^/\s\"']+|/home/[^/\s\"']+|[A-Za-z]:\\\\?Users\\\\?|/content/drive|My Drive)")
SECRET = re.compile(r"(drive\.mount\(|api[_-]?key\s*=|token\s*=\s*['\"]|sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}"
                    r"|AIza[0-9A-Za-z_-]{20,}|userdata\.get\()", re.IGNORECASE)
BADGE = re.compile(r"\(https://colab\.research\.google\.com/github/([^)\s]+)\)")
SETTING = re.compile(r'^(REPO|BRANCH|LESSON_DIR) = "([^"]*)"', re.MULTILINE)
DEK_LIMIT = 120
SIZE_LIMIT_MB = 20


def front_matter(text):
    text = text.replace("\r\n", "\n")              # a Windows checkout may have CRLF line ends
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    fields = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "-")):
            key, value = line.split(":", 1)
            value = value.strip()
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]                     # surrounding quotes only
            fields[key.strip()] = value
    return fields


def check_notebook(path, root, cfg):
    rel = path.relative_to(root).as_posix()
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return [f"{rel}: not valid JSON ({error})"]
    problems = []
    if nb.get("nbformat") != 4:
        problems.append(f"{rel}: expected nbformat 4")
    try:
        import nbformat
    except ImportError:
        pass
    else:
        try:
            nbformat.validate(nbformat.reads(json.dumps(nb), as_version=4))
        except nbformat.ValidationError as error:
            problems.append(f"{rel}: fails the notebook schema ({str(error).splitlines()[0]})")
    cells = nb.get("cells", [])
    for number, cell in enumerate(cells, 1):
        source = "".join(cell.get("source", []))
        if cell.get("cell_type") == "code" and (cell.get("outputs") or cell.get("execution_count")):
            problems.append(f"{rel}: cell {number} has saved output; clear all outputs before committing")
        if HOME_PATH.search(source):
            problems.append(f"{rel}: cell {number} names a home folder or Drive path; use paths relative to the lesson")
        if cell.get("cell_type") == "code" and SECRET.search(source):
            problems.append(f"{rel}: cell {number} mounts Drive or holds a key or token; core lessons can't need them")
    expected = new_course.colab_url(cfg["github_repo"], cfg["branch"], rel)
    first = "".join(cells[0].get("source", [])) if cells else ""
    badge = BADGE.search(first)
    if not badge:
        problems.append(f"{rel}: first cell has no Open in Colab badge")
    elif "https://colab.research.google.com/github/" + badge.group(1) != expected:
        problems.append(f"{rel}: Colab badge points to {badge.group(1)}, expected {expected.split('/github/')[1]}")
    settings = {}
    for cell in cells:
        if cell.get("cell_type") == "code":
            settings = dict(SETTING.findall("".join(cell.get("source", []))))
            if settings:
                break
    want = {"REPO": cfg["github_repo"], "BRANCH": cfg["branch"], "LESSON_DIR": path.parent.relative_to(root).as_posix()}
    if settings != want:
        problems.append(f"{rel}: setup cell should set {want}, found {settings or 'no setup cell'}")
    return problems


def check_article(path, root):
    rel = path.relative_to(root).as_posix()
    fields = front_matter(path.read_text(encoding="utf-8"))
    if fields is None:
        return [f"{rel}: no front matter between --- lines"]
    problems = [f"{rel}: front matter needs {key}" for key in ("title", "dek", "date", "status") if not fields.get(key)]
    if len(fields.get("dek", "")) > DEK_LIMIT:
        problems.append(f"{rel}: dek is {len(fields['dek'])} characters; {DEK_LIMIT} at most")
    if fields.get("status") and fields["status"] not in ("draft", "published"):
        problems.append(f"{rel}: status is draft or published")
    return problems


def check_data(course, root):
    rel = course.relative_to(root).as_posix()
    data = course / "data"
    if not (data / "SOURCES.md").is_file():
        return []
    problems = []
    listed = coursekit.read_sources(data / "SOURCES.md")
    for name, row in listed.items():
        if not re.fullmatch(r"[0-9a-f]{64}", row.get("sha-256", "").lower()):
            problems.append(f"{rel}/data/SOURCES.md: {name} has no SHA-256")
        for column in ("source", "licence"):
            if not row.get(column):
                problems.append(f"{rel}/data/SOURCES.md: {name} has no {column}")
    for path in sorted(p for p in data.rglob("*") if p.is_file() and p.name not in ("SOURCES.md", ".gitkeep")):
        name = path.relative_to(data).as_posix()
        if path.stat().st_size > SIZE_LIMIT_MB * 1024 * 1024:
            problems.append(f"{rel}/data/{name}: over {SIZE_LIMIT_MB} MB; link to it instead")
        if name not in listed:
            problems.append(f"{rel}/data/{name}: not listed in data/SOURCES.md")
        elif coursekit.sha256(path) != listed[name].get("sha-256", "").lower():
            problems.append(f"{rel}/data/{name}: SHA-256 differs from data/SOURCES.md")
    return problems


def lessons(course):
    folder = course / "lessons"
    return sorted(p for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []


def check_course(course, root):
    cfg = new_course.config(root)
    rel = course.relative_to(root).as_posix()
    problems = [f"{rel}: missing {name}" for name in COURSE_FILES if not (course / name).is_file()]
    problems += check_data(course, root)
    for lesson in lessons(course):
        lrel = lesson.relative_to(root).as_posix()
        if not re.fullmatch(r"\d\d-[a-z0-9]+(?:-[a-z0-9]+)*", lesson.name):
            problems.append(f"{lrel}: lesson folders are NN-slug, e.g. 01-least-squares")
        problems += [f"{lrel}: missing {name}" for name in LESSON_FILES if not (lesson / name).is_file()]
        for notebook in sorted(lesson.glob("*.ipynb")):
            problems += check_notebook(notebook, root, cfg)
        if (lesson / "article.qmd").is_file():
            problems += check_article(lesson / "article.qmd", root)
    return problems


def run_notebook(path, root, timeout):
    try:
        import nbformat
        from nbclient import NotebookClient
    except ImportError:
        return [f"{path}: --run needs requirements-dev.txt installed"]
    nb = nbformat.read(path, as_version=4)
    try:
        NotebookClient(nb, timeout=timeout, kernel_name="python3",
                       resources={"metadata": {"path": str(path.parent)}}).execute()
    except Exception as error:  # nbclient raises CellExecutionError and others
        lines = [line for line in str(error).strip().splitlines() if line.strip()]
        return [f"{path.relative_to(root).as_posix()}: failed: {lines[-1] if lines else error}"]
    print(f"ran      {path.relative_to(root).as_posix()}")
    return []


def courses(root):
    base = root / "courses"
    return sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []


def scratch_copy(root):
    """A copy of the tools, templates and config with one generated course and lesson."""
    scratch = Path(tempfile.mkdtemp(prefix="course-check-"))
    for name in ("tools", "templates"):
        shutil.copytree(root / name, scratch / name, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(root / "course-config.json", scratch / "course-config.json")
    (scratch / "courses").mkdir()
    new_course.create_course("template-check", "Template check", list(new_course.EXTRAS), root=scratch)
    new_course.create_lesson("template-check", "least-squares", "Least squares", root=scratch)
    return scratch


def check(root, run=False, only=None, timeout=600):
    folders = [f for f in courses(root) if not only or f.name == only]
    problems = []
    for course in folders:
        problems += check_course(course, root)
        if run:
            for lesson in lessons(course):
                for notebook in sorted(lesson.glob("*.ipynb")):
                    problems += run_notebook(notebook, root, timeout)
    return folders, problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("root", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--run", action="store_true", help="also execute every notebook")
    parser.add_argument("--only", help="check one course folder by name")
    parser.add_argument("--template", action="store_true",
                        help="check a scratch course generated from templates/ instead")
    parser.add_argument("--timeout", type=int, default=600, help="seconds per cell with --run")
    args = parser.parse_args(argv)
    root = scratch_copy(args.root.resolve()) if args.template else args.root.resolve()
    try:
        folders, problems = check(root, args.run, args.only, args.timeout)
    finally:
        if args.template:
            shutil.rmtree(root, ignore_errors=True)
    for line in problems:
        print("PROBLEM  " + line)
    print(f"{len(folders)} course folder(s), {len(problems)} problem(s).")
    return 1 if problems or not folders else 0


if __name__ == "__main__":
    sys.exit(main())
