# {{course}}

| | |
|---|---|
| Term | *(e.g. Spring 2027)* |
| Main method shown | *(e.g. ridge regression, gradient descent, a random forest)* |
| Data | see `data/SOURCES.md` |
| Status | template |

## What's here

- `notebook.ipynb`: one reproducible notebook with the course's main method on real data, checked against a known answer.
- `article.md`: the same work written for a general reader, ready to move to Smoking Mirror's Articles section.
- `data/`: the data, each file listed with its source, licence and checksum in `data/SOURCES.md`.
- `requirements.txt`: the packages the notebook needs, pinned.

## Run it

```bash
cd courses/<this-folder>
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
jupyter lab notebook.ipynb        # or: python3 ../../tools/check_courses.py --run
```

## In short sessions

Each numbered section of the notebook is one sitting of 10 to 20 minutes:

0. Setup (once)
1. Write the question
2. Get the data in and list it in `data/SOURCES.md`
3. Look at it
4. Write the method out by hand, then compare with the library
5. Check against something known
6. Make the table and figure
7. Write three plain sentences, then the article

## Before pushing (this repository is public)

- The course allows sharing your work publicly. Some courses don't, for graded assignments.
- No personal details, student IDs, grades or instructor feedback.
- Every data file's licence allows redistribution, or the file stays out of git and `data/SOURCES.md` says where to get it.
- `python3 tools/check_courses.py` passes from the repository root.
