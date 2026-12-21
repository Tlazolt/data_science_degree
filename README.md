# data_science_degree

Original lessons and exercises for a data science degree and beyond: one
folder per course, each made of short lessons that run the same in Google
Colab, Jupyter and VS Code, on Windows and Linux.

## Layout

| Path | What it is |
|---|---|
| `courses/<course>/` | One course: `README.md`, `requirements.txt`, `data/SOURCES.md`, and `lessons/` |
| `courses/<course>/lessons/NN-<slug>/` | One lesson: `lesson.ipynb`, `practice.ipynb`, `solutions.ipynb`, `article.qmd`, `README.md` |
| `templates/` | What every new course and lesson starts from |
| `tools/new_course.py` | Makes a course or the next lesson from the templates, never overwriting anything |
| `tools/coursekit.py` | What each notebook's setup cell calls: paths, packages, seeds, CPU or GPU, checked data |
| `tools/check_courses.py` | Checks every course before it's pushed; `--run` runs the notebooks |
| `course-config.json` | The GitHub repository and branch the Colab badges point to |
| `docs/decisions.md` | Why the template is built the way it is |

## Courses

| Course | Status |
|---|---|
| [Machine learning](courses/machine-learning/) | pending: lesson plan waits for the course syllabus |
| [Numerical optimization](courses/numerical-optimization/) | pending: lesson plan waits for the course syllabus |
| [Regression analysis](courses/regression-analysis/) | pending: lesson plan waits for the course syllabus |

## Start a course or a lesson

```bash
python tools/new_course.py course regression-analysis "Regression analysis" --with references,projects
python tools/new_course.py lesson regression-analysis least-squares "Least squares"
```

Optional course folders for `--with`: `figures`, `references`, `exercises`,
`projects`, `assessments`. Each lesson starts as a complete worked example
(least squares with invented wildfire data) that shows every part of the
lesson structure; replace it with the lesson's own topic.

Every notebook gets an **Open in Colab** badge and a setup cell built from
`course-config.json` and the notebook's own path. Core lessons need no GPU,
login, private file or paid service.

## Lesson structure

`lesson.ipynb` follows this order where it helps, in sections of 10 to 20
minutes: objectives and prerequisites with a retrieval warm-up; a motivating
problem; intuition; the mathematics in LaTeX with a table of symbols and the
assumptions; a worked example by hand; strategies and alternatives; the
Python implementation and figures; interpretation; common mistakes with
diagnostics; applications; a summary with spaced-review questions and a
reflection.

`practice.ipynb` moves from guided to independent work, mixes in an earlier
topic and ends with an unfamiliar problem. Its checks explain what is wrong
without storing the answer. `solutions.ipynb` works every exercise, with other
approaches. `article.qmd` is a Quarto draft of the lesson for a general reader.

## Before pushing (this repository is public)

No personal details, enrollment records, instructor messages, restricted or
copyrighted course materials, graded solutions or exam materials, keys or
personal paths. University-assigned work goes in a course's `coursework/`
folder, which git ignores. Then:

```bash
python tools/check_courses.py
python -m unittest discover -s tests
pip install -r requirements-dev.txt -r templates/course/requirements.txt
python tools/check_courses.py --template --run
```
