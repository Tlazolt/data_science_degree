#!/usr/bin/env python3
"""Check every course folder before it goes public. Standard library only.

    python3 tools/check_courses.py           # structure, data and notebook checks
    python3 tools/check_courses.py --run     # also run each notebook top to bottom
                                             # (needs the course's requirements.txt installed)

A course folder lives in courses/ and holds README.md, notebook.ipynb,
article.md, requirements.txt and data/SOURCES.md. The checks:

1. The files are there.
2. The notebook is valid JSON in nbformat 4, with every output cleared. Saved
   outputs make big diffs and can carry local paths or stray data into a
   public repository.
3. No cell names a home folder (/Users/..., /home/..., C:\\Users\\...).
4. Every file in data/ is listed in data/SOURCES.md, its SHA-256 matches, and
   none is over the size limit (GitHub refuses files over 100 MB).
5. article.md has front matter with a title, a dek of 120 characters or fewer
   (Smoking Mirror's limit), a date and a status of draft or published.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

REQUIRED = ("README.md", "notebook.ipynb", "article.md", "requirements.txt", "data/SOURCES.md")
HOME_PATH = re.compile(r"(/Users/[^/\s\"']+|/home/[^/\s\"']+|[A-Za-z]:\\\\?Users\\\\?)")
SHA = re.compile(r"^[0-9a-f]{64}$")
DEK_LIMIT = 120
SIZE_LIMIT_MB = 20


def front_matter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    fields = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "-")):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip("\"'")
    return fields


def listed_sources(path):
    """file name -> sha256 from the table in data/SOURCES.md."""
    listed = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip(" `") for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and SHA.match(cells[-1]):
            listed[cells[0]] = cells[-1]
    return listed


def check_notebook(path, rel):
    problems = []
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return [f"{rel}: not valid JSON ({error})"]
    if nb.get("nbformat") != 4:
        problems.append(f"{rel}: expected nbformat 4")
    for number, cell in enumerate(nb.get("cells", []), 1):
        source = "".join(cell.get("source", []))
        if cell.get("cell_type") == "code" and (cell.get("outputs") or cell.get("execution_count")):
            problems.append(f"{rel}: cell {number} has saved output; clear all outputs before committing")
        if HOME_PATH.search(source):
            problems.append(f"{rel}: cell {number} names a home folder; use paths relative to the course")
    return problems


def check_course(folder, root):
    rel = folder.relative_to(root)
    problems = [f"{rel}: missing {name}" for name in REQUIRED if not (folder / name).is_file()]
    if (folder / "notebook.ipynb").is_file():
        problems += check_notebook(folder / "notebook.ipynb", rel / "notebook.ipynb")
    data = folder / "data"
    if (data / "SOURCES.md").is_file():
        listed = listed_sources(data / "SOURCES.md")
        for path in sorted(p for p in data.rglob("*") if p.is_file() and p.name != "SOURCES.md"):
            name = path.relative_to(data).as_posix()
            if path.name == ".gitkeep":
                continue
            if path.stat().st_size > SIZE_LIMIT_MB * 1024 * 1024:
                problems.append(f"{rel}/data/{name}: over {SIZE_LIMIT_MB} MB; link to it instead")
            if name not in listed:
                problems.append(f"{rel}/data/{name}: not listed in data/SOURCES.md")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != listed[name]:
                problems.append(f"{rel}/data/{name}: SHA-256 differs from data/SOURCES.md")
    if (folder / "article.md").is_file():
        fields = front_matter((folder / "article.md").read_text(encoding="utf-8"))
        if fields is None:
            problems.append(f"{rel}/article.md: no front matter between --- lines")
        else:
            for key in ("title", "dek", "date", "status"):
                if not fields.get(key):
                    problems.append(f"{rel}/article.md: front matter needs {key}")
            if len(fields.get("dek", "")) > DEK_LIMIT:
                problems.append(f"{rel}/article.md: dek is {len(fields['dek'])} characters; "
                                f"{DEK_LIMIT} at most")
            if fields.get("status") and fields["status"] not in ("draft", "published"):
                problems.append(f"{rel}/article.md: status is draft or published")
    return problems


def run_notebook(folder, timeout):
    try:
        import nbformat
        from nbclient import NotebookClient
    except ImportError:
        return [f"{folder}: --run needs nbclient and nbformat (pip install -r requirements.txt)"]
    nb = nbformat.read(folder / "notebook.ipynb", as_version=4)
    try:
        NotebookClient(nb, timeout=timeout, resources={"metadata": {"path": str(folder)}}).execute()
    except Exception as error:  # nbclient raises CellExecutionError and others
        return [f"{folder}: notebook failed: {str(error).strip().splitlines()[-1]}"]
    return []


def courses(root):
    base = root / "courses"
    return sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--run", action="store_true", help="also execute each notebook")
    parser.add_argument("--only", help="check one course folder by name")
    parser.add_argument("--timeout", type=int, default=600, help="seconds per cell with --run")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    folders = [f for f in courses(root) if not args.only or f.name == args.only]
    problems = []
    for folder in folders:
        problems += check_course(folder, root)
        if args.run:
            problems += run_notebook(folder, args.timeout)
    for line in problems:
        print("PROBLEM  " + line)
    print(f"{len(folders)} course folder(s), {len(problems)} problem(s).")
    return 1 if problems or not folders else 0


if __name__ == "__main__":
    sys.exit(main())
