# AGENTS.md: how any model or person works here

Original lessons for a data science degree. `README.md` is the map and holds
the lesson structure; `docs/decisions.md` says why it is built this way. Each
workflow below is scripts plus plain steps; none needs a particular AI.

## Rules

1. **This repository is public.** No personal details, enrollment records,
   instructor messages, course materials under copyright, graded solutions,
   exam content, keys or personal paths. University work goes in a course's
   `coursework/` folder, which git ignores.
2. Work on a branch and open a pull request. The owner merges.
3. Write lessons from scratch. Do not paste from a textbook or a syllabus.
4. Core lessons need no GPU, login, private file or paid service.
5. Never invent a data source. Every data file is listed in the course's
   `data/SOURCES.md`; invented data is labeled as invented.

`python` below means Python 3.11 or newer. On Windows it may be only a
Microsoft Store stub; use the full path of a real Python.

## W1. Add a lesson

1. `python tools/new_course.py lesson <course> <slug> "<Title>"`. The course is
   a folder name in `courses/`. It makes the next numbered folder in
   `courses/<course>/lessons/` and never overwrites anything.
2. The three notebooks start as a worked example about least squares;
   `article.qmd` and the lesson's `README.md` start as outlines. Rewrite all
   five for your topic, introductions included. "Lesson structure" in the main
   `README.md` gives the order of sections in `lesson.ipynb`. Keep the badges,
   the setup cells and every front-matter field of `article.qmd`; set its
   `date`.
3. Run W3.

Check: `python tools/check_courses.py --only <course>` exits 0 and says
"0 problem(s)".

## W2. Start a course

1. `python tools/new_course.py course <slug> "<Title>"`; add
   `--with references,projects` for optional folders.
2. Add the course to the table in `README.md`.
3. Run W3.

Check: `python tools/check_courses.py` counts one more course folder and says
"0 problem(s)".

## W3. Check before pushing

1. `python tools/check_courses.py`
2. `python -m unittest discover -s tests`
3. If a notebook or the template changed, make a virtual environment and use its
   Python from here on. On Windows give it a short path, such as `C:\venvs\dsd`:
   under a long one the install fails with "No such file or directory".
   `python -m pip install -r requirements-dev.txt -r templates/course/requirements.txt`,
   then `python tools/check_courses.py --only <course> --run` for a course, or
   `python tools/check_courses.py --template --run` for the template.
4. `git add` the new files, then read `git diff --cached` once for rule 1. The
   checker cannot recognize a private
   detail or a copied passage.

Check: every command exits 0. The `courses` workflow runs them again on the
pull request.
