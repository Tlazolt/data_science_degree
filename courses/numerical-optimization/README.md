# Numerical optimization

| | |
|---|---|
| Status | pending: lesson plan waits for the course syllabus |
| Lessons | `lessons/`, numbered in order |
| Data | listed in `data/SOURCES.md` |

## Learning objectives

*(What you can do by the end of the course.)*

## Prerequisites

*(What to know first.)*

## Run it

Every notebook has an **Open in Colab** badge at the top and a setup cell that
works the same everywhere. Core lessons need no GPU, login or paid service.

- **Google Colab:** click the badge. The setup cell fetches this public
  repository and installs anything missing from `requirements.txt`.
- **Windows (VS Code or Jupyter):** from the repository folder,
  `py -m venv .venv`, `.venv\Scripts\activate`,
  `pip install -r courses\numerical-optimization\requirements.txt jupyterlab`,
  then open the notebook from its own folder.
- **Linux or macOS:** `python3 -m venv .venv && . .venv/bin/activate`,
  `pip install -r courses/numerical-optimization/requirements.txt jupyterlab`, then
  `jupyter lab`.

**Data folder.** Lessons read data through `lesson.data("file.csv")`, which
checks each file against `data/SOURCES.md` and downloads a listed file if it
is missing. To keep large files elsewhere, set `COURSE_DATA_DIR` to that folder.

**Optional GPU.** In Colab, *Runtime → Change runtime type → GPU*, then call
`coursekit.setup(prefer_gpu=True)`; `lesson.device` becomes `cuda` if one is
there. Every core lesson still runs on a CPU.

## Save your progress

- **Google Drive:** in Colab, *File → Save a copy in Drive*. To keep data on
  Drive, mount it (`from google.colab import drive; drive.mount("/content/drive")`)
  and set `COURSE_DATA_DIR` to a folder there. Keep Drive paths out of
  committed notebooks.
- **GitHub:** in Colab, *File → Save a copy in GitHub* to your own branch.
  Locally, commit and push with git. Before either, *Restart and run all*,
  then clear outputs.

## Original work and university coursework

This folder holds original lessons and exercises only. University-assigned
work goes in a `coursework/` folder inside this course, which git ignores, so
it never reaches this public repository.

## Before pushing (this repository is public)

- No personal details, student IDs, grades, enrollment records or instructor
  messages.
- No restricted course materials, textbook reproductions, graded solutions or
  exam materials.
- Every data file's licence allows redistribution, or the file stays out of
  git and `data/SOURCES.md` gives its download link.
- `python tools/check_courses.py` passes from the repository root.
