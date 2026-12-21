#!/usr/bin/env python3
"""Start a course folder from the template. Standard library only.

    python3 tools/new_course.py regression-analysis "Regression analysis"

Copies courses/_template/ to courses/<slug>/ and puts the course name in
place of {{course}} in the README, notebook and article.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "courses" / "_template"
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FILLED = ("README.md", "notebook.ipynb", "article.md")


def create(slug, title, root=ROOT):
    if not SLUG.match(slug):
        raise ValueError("slug is lower case words joined by hyphens, e.g. numerical-optimization")
    target = root / "courses" / slug
    if target.exists():
        raise FileExistsError(f"{target.relative_to(root)} already exists")
    shutil.copytree(root / "courses" / "_template", target,
                    ignore=shutil.ignore_patterns("figures", ".ipynb_checkpoints"))
    safe = title.replace("\\", "").replace('"', "'")   # stays valid inside JSON and YAML strings
    for name in FILLED:
        path = target / name
        path.write_text(path.read_text(encoding="utf-8").replace("{{course}}", safe), encoding="utf-8")
    readme = target / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("| Status | template |", "| Status | started |"),
                      encoding="utf-8")
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("slug", help="folder name, e.g. machine-learning")
    parser.add_argument("title", help="course name as it should read, e.g. \"Machine learning\"")
    args = parser.parse_args(argv)
    try:
        target = create(args.slug, args.title)
    except (ValueError, FileExistsError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"created {target.relative_to(ROOT)}; open {target.relative_to(ROOT)}/notebook.ipynb to start")
    return 0


if __name__ == "__main__":
    sys.exit(main())
