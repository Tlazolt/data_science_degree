#!/usr/bin/env python3
"""Start a course, or add a lesson to one, from templates/. Standard library only.

    python tools/new_course.py course regression-analysis "Regression analysis"
    python tools/new_course.py course machine-learning "Machine learning" --with references,projects
    python tools/new_course.py lesson regression-analysis least-squares "Least squares"

A course gets README.md, requirements.txt and data/SOURCES.md, plus any of the
optional folders named with --with. A lesson goes in lessons/NN-<slug>/ with
lesson.ipynb, practice.ipynb, solutions.ipynb, article.qmd and README.md.

Every notebook gets an Open in Colab badge and a setup cell built from the
repository and branch in course-config.json and the notebook's own path, so
links stay right in every new course. Nothing that already exists is ever
overwritten: the command stops instead.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LESSON_FILES = ("lesson.ipynb", "practice.ipynb", "solutions.ipynb", "article.qmd", "README.md")
NOTEBOOKS = ("lesson", "practice", "solutions")
EXTRAS = {
    "figures": "Figures used by more than one lesson. A lesson's own figures go in its `figures/` folder.",
    "references": "Notes on sources: citations, links and short summaries in your own words. "
                  "No copies of copyrighted texts.",
    "exercises": "Original exercises that span several lessons, for mixed and cumulative review.",
    "projects": "Original longer projects that apply the course to a real question.",
    "assessments": "Original self-assessments and review quizzes. No exam or graded course materials.",
}


def config(root: Path = ROOT) -> dict:
    data = json.loads((root / "course-config.json").read_text(encoding="utf-8"))
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", data.get("github_repo", "")) or not data.get("branch"):
        raise ValueError("course-config.json needs github_repo (owner/name) and branch")
    return data


def colab_url(repo: str, branch: str, path: str) -> str:
    return f"https://colab.research.google.com/github/{repo}/blob/{branch}/{path}"


def _check_slug(slug: str):
    if not SLUG.match(slug):
        raise ValueError(f"{slug!r}: use lower-case words joined by hyphens, e.g. numerical-optimization")


def _fill(text: str, values: dict, json_strings: bool) -> str:
    for key, value in values.items():
        if json_strings:
            value = json.dumps(value)[1:-1]
        text = text.replace("{{" + key + "}}", value)
    left = re.search(r"\{\{[a-z_]+\}\}", text)
    if left:
        raise ValueError(f"unfilled placeholder {left.group()}")
    return text


def _write_all(target: Path, files: dict):
    """Write every file under a folder that must not exist yet. Rendered first, so a
    template error leaves nothing behind; opened with "x", so nothing is overwritten."""
    target.mkdir(parents=True, exist_ok=False)
    for rel, text in files.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)


def _title(text: str) -> str:
    return " ".join(text.split())                                       # one line, no stray newlines


def create_course(slug: str, title: str, extras=(), status: str = "started", root: Path = ROOT) -> Path:
    _check_slug(slug)
    unknown = set(extras) - set(EXTRAS)
    if unknown:
        raise ValueError(f"unknown folder(s) {', '.join(sorted(unknown))}; choose from {', '.join(EXTRAS)}")
    target = root / "courses" / slug
    if target.exists():
        raise FileExistsError(f"courses/{slug} already exists; nothing was changed")
    values = {"course_title": _title(title), "course_slug": slug, "status": _title(status)}
    template = root / "templates" / "course"
    files = {source.relative_to(template).as_posix(): _fill(source.read_text(encoding="utf-8"), values, False)
             for source in sorted(p for p in template.rglob("*") if p.is_file())}
    for name in extras:
        files[f"{name}/README.md"] = f"# {name.capitalize()}\n\n{EXTRAS[name]}\n"
    _write_all(target, files)
    return target


def _course_title(course: Path) -> str:
    first = course.joinpath("README.md").read_text(encoding="utf-8").splitlines()[0]
    return first.lstrip("# ").strip() or course.name


def create_lesson(course_slug: str, slug: str, title: str, root: Path = ROOT) -> Path:
    _check_slug(course_slug)
    _check_slug(slug)
    course = root / "courses" / course_slug
    if not (course / "README.md").is_file():
        raise FileNotFoundError(f"courses/{course_slug} doesn't exist; create the course first")
    lessons = course / "lessons"
    existing = sorted(p.name for p in lessons.iterdir() if p.is_dir()) if lessons.is_dir() else []
    if any(name.split("-", 1)[-1] == slug for name in existing):
        raise FileExistsError(f"a lesson named {slug} already exists in courses/{course_slug}; nothing was changed")
    numbers = [int(name[:2]) for name in existing if name[:2].isdigit()]
    folder = f"{max(numbers, default=0) + 1:02d}-{slug}"
    target = lessons / folder
    lesson_dir = target.relative_to(root).as_posix()
    cfg = config(root)
    values = {
        "course_title": _course_title(course),
        "lesson_title": _title(title),
        "repo": cfg["github_repo"],
        "branch": cfg["branch"],
        "lesson_dir": lesson_dir,
        **{f"colab_{nb}": colab_url(cfg["github_repo"], cfg["branch"], f"{lesson_dir}/{nb}.ipynb")
           for nb in NOTEBOOKS},
    }
    template = root / "templates" / "lesson"
    files = {}
    for name in LESSON_FILES:
        text = (template / name).read_text(encoding="utf-8")
        if name == "article.qmd":
            values_here = {**values, "lesson_title": values["lesson_title"].replace("\\", "").replace('"', "'")}
        else:
            values_here = values
        filled = _fill(text, values_here, json_strings=name.endswith(".ipynb"))
        if name.endswith(".ipynb"):
            json.loads(filled)                                          # fail before writing a broken file
        files[name] = filled
    _write_all(target, files)
    return target


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="kind", required=True)
    course = sub.add_parser("course", help="start a course folder")
    course.add_argument("slug", help="folder name, e.g. machine-learning")
    course.add_argument("title", help='course name as it should read, e.g. "Machine learning"')
    course.add_argument("--with", dest="extras", default="",
                        help="optional folders, comma separated: " + ", ".join(EXTRAS))
    course.add_argument("--status", default="started", help="status line for the README")
    lesson = sub.add_parser("lesson", help="add the next numbered lesson to a course")
    lesson.add_argument("course", help="the course's folder name")
    lesson.add_argument("slug", help="lesson folder name, e.g. least-squares")
    lesson.add_argument("title", help="lesson title as it should read")
    args = parser.parse_args(argv)
    try:
        if args.kind == "course":
            extras = [e.strip() for e in args.extras.split(",") if e.strip()]
            target = create_course(args.slug, args.title, extras, args.status)
        else:
            target = create_lesson(args.course, args.slug, args.title)
    except (ValueError, FileExistsError, FileNotFoundError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"created {target.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
