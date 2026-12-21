# Decisions

Short records of how the course template is built and why. Newest first.

## 2026-12-21: Colab-first notebooks, one format (D2-06)

- **Format.** Standard Jupyter `.ipynb` is the only notebook format. No
  duplicate `.py` or `.qmd` copies are kept. Quarto can render `.ipynb`
  directly and `marimo convert` can import it, so both stay open later. The
  setup cell installs packages through `subprocess`, not `%pip`, so a notebook
  has no IPython magics to trip a conversion.
- **Environments.** Google Colab first, Windows VS Code and Jupyter second,
  Linux kept working. One setup cell serves all of them: in Colab it shallow
  clones this public repository and moves into the lesson's folder, so the
  same relative paths work everywhere. No login or key is involved.
- **Badges.** Badge URLs and the setup cell's repository, branch and folder
  come from `course-config.json` and the notebook's path when the lesson is
  made. `check_courses.py` fails a notebook whose badge or setup cell doesn't
  match where it sits, so a moved or copied lesson is caught. The branch is
  `main`, where lessons live once merged; badges on an unmerged branch point
  to `main` and open only after merging.
- **Shared code.** Path finding, package checks, seeds, device choice and
  checked data loading live once in `tools/coursekit.py`, tested by the unit
  tests, instead of being copied into every notebook.
- **Packages.** Lesson packages are pinned in each course's
  `requirements.txt` for local runs. In Colab only missing packages are
  installed, so Colab's own versions are kept. Notebook-running tools are in
  `requirements-dev.txt`.
- **Data.** `data/SOURCES.md` records source, licence, date retrieved,
  limitations and SHA-256 for every file, with an optional download link for
  files that can't be redistributed. `COURSE_DATA_DIR` moves the data folder
  (for example to Drive) without changing a notebook.
- **Course layout.** A course holds lessons; a lesson holds lesson, practice,
  solutions, article and README. Optional course folders (`figures`,
  `references`, `exercises`, `projects`, `assessments`) are made only when
  asked for, to avoid empty files. University-assigned work stays in an
  ignored `coursework/` folder.
- **Overwriting.** The generator renders everything first and opens each file
  in exclusive-create mode in a folder that must not exist, so it can't
  overwrite work and leaves nothing behind when it fails. There is no force
  option.
- **Validation.** CI (free GitHub-hosted runners, Linux and Windows) runs the
  unit tests, the structure checks, every notebook in `courses/` and a course
  freshly generated from the templates, each notebook in a fresh kernel.

## Recommendations, not yet done

- A `relink` command to rewrite badges if `course-config.json` changes.
- A blank lesson skeleton option beside the worked-example template.
- Spaced-review questions exported to the Anki deck builder (D2-03).
- A Colab smoke test by hand on the first real lesson, since CI can't run Colab.
