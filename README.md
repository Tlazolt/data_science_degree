# data_science_degree

Completed coursework, one folder per course: a reproducible notebook that
shows the course's main method on real data, and an article that explains it
for a general reader.

## Layout

| Path | What it is |
|---|---|
| `courses/_template/` | The starting point for every course |
| `courses/<course>/` | One course: `notebook.ipynb`, `article.md`, `data/`, `requirements.txt`, `README.md` |
| `tools/new_course.py` | Makes a new course folder from the template |
| `tools/check_courses.py` | Checks every course before it's pushed; `--run` also runs the notebooks |

## Start a course

```bash
python3 tools/new_course.py regression-analysis "Regression analysis"
```

Then work through the notebook's numbered sections. Each one is sized for a
10 to 20 minute sitting, so a course can move forward in short sessions.

## Before pushing

This repository is public. Check that the course allows sharing your work,
that nothing personal is in it, and that every data file may be shared.
Then:

```bash
python3 tools/check_courses.py
python3 -m unittest discover -s tests
```
