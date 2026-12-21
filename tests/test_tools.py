import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_courses  # noqa: E402
import coursekit  # noqa: E402
import new_course  # noqa: E402


def scratch(branch="main"):
    """A scratch repository: tools, templates, a config and an empty courses/ folder."""
    root = Path(tempfile.mkdtemp())
    for name in ("tools", "templates"):
        shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns("__pycache__"))
    (root / "courses").mkdir()
    (root / "course-config.json").write_text(json.dumps({"github_repo": "someone/some-repo", "branch": branch}))
    return root


def read_nb(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_nb(path, nb):
    Path(path).write_text(json.dumps(nb), encoding="utf-8")


def files_under(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}


class Generator(unittest.TestCase):
    def setUp(self):
        self.root = scratch()
        self.course = new_course.create_course("numerical-optimization", 'Numerical "optimization"',
                                               ["references", "assessments"], root=self.root)
        self.lesson = new_course.create_lesson("numerical-optimization", "line-search", "Line search", root=self.root)

    def test_generated_course_and_lesson_pass_every_check(self):
        self.assertEqual(check_courses.check_course(self.course, self.root), [])
        self.assertTrue((self.course / "references" / "README.md").is_file())
        self.assertFalse((self.course / "projects").exists(), "optional folders only when asked for")
        self.assertEqual(sorted(p.name for p in self.lesson.iterdir()), sorted(new_course.LESSON_FILES))

    def test_no_placeholder_survives(self):
        for path in list(self.course.rglob("*.md")) + list(self.lesson.iterdir()):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"\{\{[a-z_]+\}\}", path.name)

    def test_badges_and_setup_cells_follow_repo_branch_and_path(self):
        for name in new_course.NOTEBOOKS:
            nb = read_nb(self.lesson / f"{name}.ipynb")
            url = ("https://colab.research.google.com/github/someone/some-repo/blob/main/"
                   f"courses/numerical-optimization/lessons/01-line-search/{name}.ipynb")
            self.assertIn(url, "".join(nb["cells"][0]["source"]))
            setup = next("".join(c["source"]) for c in nb["cells"] if "LESSON_DIR =" in "".join(c["source"]))
            self.assertIn('LESSON_DIR = "courses/numerical-optimization/lessons/01-line-search"', setup)
        readme = (self.lesson / "README.md").read_text(encoding="utf-8")
        self.assertIn("/blob/main/courses/numerical-optimization/lessons/01-line-search/practice.ipynb", readme)

    def test_branch_comes_from_config(self):
        root = scratch(branch="study")
        new_course.create_course("machine-learning", "Machine learning", root=root)
        lesson = new_course.create_lesson("machine-learning", "logistic", "Logistic regression", root=root)
        self.assertIn("/blob/study/courses/machine-learning/lessons/01-logistic/lesson.ipynb",
                      "".join(read_nb(lesson / "lesson.ipynb")["cells"][0]["source"]))

    def test_titles_with_quotes_stay_valid_json_and_yaml(self):
        nb = read_nb(self.lesson / "lesson.ipynb")
        self.assertIn('Numerical \\"optimization\\"', json.dumps(nb))
        lesson = new_course.create_lesson("numerical-optimization", "newton", 'Newton\'s "method"', root=self.root)
        title = check_courses.front_matter((lesson / "article.qmd").read_text(encoding="utf-8"))["title"]
        self.assertEqual(title, "Newton's 'method'")

    def test_lessons_are_numbered_in_order(self):
        second = new_course.create_lesson("numerical-optimization", "newton", "Newton", root=self.root)
        self.assertEqual(second.name, "02-newton")

    def test_existing_work_is_never_overwritten(self):
        (self.lesson / "lesson.ipynb").write_text("my own work", encoding="utf-8")
        before = files_under(self.root / "courses")
        with self.assertRaises(FileExistsError):
            new_course.create_course("numerical-optimization", "Again", root=self.root)
        with self.assertRaises(FileExistsError):
            new_course.create_lesson("numerical-optimization", "line-search", "Again", root=self.root)
        self.assertEqual(files_under(self.root / "courses"), before)

    def test_bad_input_leaves_nothing_behind(self):
        with self.assertRaises(ValueError):
            new_course.create_course("Bad Name", "Bad", root=self.root)
        with self.assertRaises(ValueError):
            new_course.create_course("ok", "Ok", ["nonsense"], root=self.root)
        with self.assertRaises(FileNotFoundError):
            new_course.create_lesson("no-such-course", "x", "X", root=self.root)
        broken = self.root / "templates" / "lesson" / "README.md"
        broken.write_text(broken.read_text(encoding="utf-8") + "{{not_a_field}}", encoding="utf-8")
        with self.assertRaises(ValueError):
            new_course.create_lesson("numerical-optimization", "half", "Half", root=self.root)
        self.assertFalse((self.course / "lessons" / "02-half").exists())
        self.assertFalse((self.root / "courses" / "ok").exists())

    def test_notebooks_match_the_official_schema(self):
        try:
            import nbformat
        except ImportError:
            self.skipTest("nbformat not installed (pip install -r requirements-dev.txt)")
        for name in new_course.NOTEBOOKS:
            nbformat.validate(nbformat.read(self.lesson / f"{name}.ipynb", as_version=4))


class Checks(unittest.TestCase):
    def setUp(self):
        self.root = scratch()
        self.course = new_course.create_course("regression-analysis", "Regression analysis", root=self.root)
        self.lesson = new_course.create_lesson("regression-analysis", "least-squares", "Least squares", root=self.root)
        self.nb_path = self.lesson / "lesson.ipynb"
        self.nb = read_nb(self.nb_path)

    def problems(self):
        return "\n".join(check_courses.check_course(self.course, self.root))

    def code_cell(self, text):
        self.nb["cells"].append({"cell_type": "code", "id": "added01", "metadata": {}, "execution_count": None,
                                 "outputs": [], "source": [text]})
        write_nb(self.nb_path, self.nb)

    def test_saved_output_is_refused(self):
        code = next(c for c in self.nb["cells"] if c["cell_type"] == "code")
        code["outputs"] = [{"output_type": "stream", "name": "stdout", "text": ["hi\n"]}]
        write_nb(self.nb_path, self.nb)
        self.assertIn("saved output", self.problems())

    def test_personal_paths_drive_and_keys_are_refused(self):
        for text, expected in (("open('/Users/someone/Desktop/data.csv')", "home folder"),
                               ("open(r'C:\\Users\\someone\\data.csv')", "home folder"),
                               ("open('/content/drive/My Drive/x.csv')", "Drive path"),
                               ("from google.colab import drive\ndrive.mount('/x')", "mounts Drive"),
                               ("API_KEY = 'abc'", "key or token")):
            self.nb = read_nb(self.nb_path)
            self.code_cell(text)
            self.assertIn(expected, self.problems(), text)
            write_nb(self.nb_path, read_nb(self.nb_path) | {"cells": self.nb["cells"][:-1]})

    def test_moved_notebook_fails_its_badge_check(self):
        moved = self.course / "lessons" / "02-moved"
        shutil.copytree(self.lesson, moved)
        problems = self.problems()
        self.assertIn("02-moved/lesson.ipynb: Colab badge points to", problems)
        self.assertIn("02-moved/lesson.ipynb: setup cell should set", problems)
        self.assertFalse([line for line in problems.splitlines() if line.startswith(
            "courses/regression-analysis/lessons/01-least-squares")], "the original lesson still passes")

    def test_missing_badge_and_badly_named_lesson_are_refused(self):
        self.nb["cells"][0]["source"] = ["# No badge here\n"]
        write_nb(self.nb_path, self.nb)
        self.assertIn("no Open in Colab badge", self.problems())
        (self.course / "lessons" / "Bad Name").mkdir()
        self.assertIn("NN-slug", self.problems())

    def test_unlisted_and_changed_data_are_refused(self):
        data = self.course / "data"
        (data / "a.csv").write_text("x\n1\n")
        self.assertIn("not listed", self.problems())
        wrong = hashlib.sha256(b"something else").hexdigest()
        with (data / "SOURCES.md").open("a") as sources:
            sources.write(f"| a.csv | Example survey | CC0 | 2027-01-02 | invented | | {wrong} |\n")
        self.assertIn("SHA-256 differs", self.problems())
        right = coursekit.sha256(data / "a.csv")
        (data / "SOURCES.md").write_text((data / "SOURCES.md").read_text().replace(wrong, right))
        self.assertEqual(self.problems(), "")

    def test_windows_line_endings_still_pass(self):
        for path in [self.lesson / "article.qmd", self.course / "data" / "SOURCES.md", *self.lesson.glob("*.ipynb")]:
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.problems(), "")

    def test_article_and_missing_files_are_refused(self):
        article = self.lesson / "article.qmd"
        article.write_text(article.read_text().replace('dek: "One plain', 'dek: "' + "x" * 130 + " One plain"))
        (self.course / "requirements.txt").unlink()
        (self.lesson / "practice.ipynb").unlink()
        problems = self.problems()
        self.assertIn("dek is", problems)
        self.assertIn("missing requirements.txt", problems)
        self.assertIn("missing practice.ipynb", problems)

    def test_repository_courses_pass(self):
        folders, problems = check_courses.check(ROOT)
        self.assertEqual(problems, [])
        self.assertTrue(folders)


class Coursekit(unittest.TestCase):
    def setUp(self):
        self.root = scratch()
        new_course.create_course("regression-analysis", "Regression analysis", root=self.root)
        self.lesson_dir = new_course.create_lesson("regression-analysis", "least-squares", "Least squares",
                                                   root=self.root)
        self.data = self.root / "courses" / "regression-analysis" / "data"

    def add_source(self, name, digest, download=""):
        with (self.data / "SOURCES.md").open("a", encoding="utf-8") as sources:
            sources.write(f"| {name} | Example agency | CC-BY-4.0 | 2027-01-02 | invented | {download} | {digest} |\n")

    def test_requirements_are_read_and_missing_ones_named(self):
        req = self.root / "req.txt"
        req.write_text("# comment\nnumpy==2.5.5\n-r other.txt\nscikit-learn>=1.5  # note\nno-such-pkg-xyz==1\n")
        self.assertEqual([n for n, _ in coursekit.read_requirements(req)], ["numpy", "scikit-learn", "no-such-pkg-xyz"])
        self.assertEqual(coursekit.import_name("scikit-learn"), "sklearn")
        with self.assertRaisesRegex(ImportError, "no-such-pkg-xyz.*pip install -r"):
            coursekit.ensure_packages(req, install=False)

    def test_colab_installs_only_what_is_missing(self):
        req = self.root / "req.txt"
        req.write_text("no-such-pkg-xyz==1\n")
        with mock.patch.object(coursekit.subprocess, "run") as run, mock.patch.dict(sys.modules, {"google.colab": object()}):
            self.assertEqual(coursekit.ensure_packages(req), ["no-such-pkg-xyz"])
        self.assertEqual(run.call_args.args[0][-1], "no-such-pkg-xyz==1")

    def test_seeds_repeat_and_cpu_is_the_default(self):
        first = coursekit.seed_everything(7)
        import random
        a = random.random()
        second = coursekit.seed_everything(7)
        self.assertEqual(a, random.random())
        if hasattr(first, "normal"):
            self.assertEqual(first.normal(), second.normal())
        self.assertEqual(coursekit.device(), "cpu")

    def test_setup_finds_paths_from_the_lesson_folder(self):
        with mock.patch.object(coursekit, "ensure_packages"), mock.patch.object(coursekit, "read_requirements",
                                                                                 return_value=[]):
            lesson = coursekit.setup(seed=1, here=self.lesson_dir)
            self.assertEqual(lesson.course_dir, self.root.resolve() / "courses" / "regression-analysis")
            self.assertEqual(lesson.data_dir, lesson.course_dir / "data")
            with mock.patch.dict(os.environ, {"COURSE_DATA_DIR": str(self.root / "elsewhere")}):
                self.assertEqual(coursekit.setup(here=self.lesson_dir).data_dir, self.root / "elsewhere")
        with self.assertRaises(FileNotFoundError):
            coursekit.setup(here=self.root / "templates")

    def test_data_is_checked_and_downloaded_once(self):
        body = b"x,y\n1,2\n"
        self.add_source("fires.csv", hashlib.sha256(body).hexdigest(), "https://example.org/fires.csv")
        sources = self.data / "SOURCES.md"
        calls = []

        def opener(url, timeout):
            calls.append(url)
            return io.BytesIO(body)

        path = coursekit.fetch_checked("fires.csv", self.data, sources, opener=opener)
        self.assertEqual(path.read_bytes(), body)
        coursekit.fetch_checked("fires.csv", self.data, sources, opener=opener)
        self.assertEqual(len(calls), 1, "a file on disk is not downloaded again")
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "does not match"):
            coursekit.fetch_checked("fires.csv", self.data, sources, opener=opener)
        with self.assertRaisesRegex(ValueError, "not listed"):
            coursekit.fetch_checked("other.csv", self.data, sources, opener=opener)

    def test_bad_download_is_not_kept(self):
        self.add_source("fires.csv", "0" * 64, "https://example.org/fires.csv")
        with self.assertRaisesRegex(ValueError, "nothing was kept"):
            coursekit.fetch_checked("fires.csv", self.data, self.data / "SOURCES.md",
                                    opener=lambda url, timeout: io.BytesIO(b"wrong"))
        self.assertEqual(sorted(p.name for p in self.data.iterdir()), ["SOURCES.md"])

    def test_unlisted_download_needs_https(self):
        self.add_source("fires.csv", "0" * 64, "")
        with self.assertRaisesRegex(FileNotFoundError, "Example agency"):
            coursekit.fetch_checked("fires.csv", self.data, self.data / "SOURCES.md")


class PracticeFeedback(unittest.TestCase):
    """The practice notebook's check explains mistakes without storing answers."""

    @classmethod
    def setUpClass(cls):
        try:
            import numpy  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("numpy not installed")
        nb = read_nb(ROOT / "templates" / "lesson" / "practice.ipynb")
        source = next("".join(c["source"]) for c in nb["cells"] if "def check_least_squares" in "".join(c["source"]))
        cls.space = {}
        exec("import numpy as np\n" + source, cls.space)

    def feedback(self, *args):
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            result = self.space["check_least_squares"](*args)
        return result, out.getvalue()

    def test_feedback(self):
        import numpy as np
        X = np.column_stack([np.ones(4), [0.0, 1, 2, 3]])
        y = np.array([1.0, 3, 4, 6])
        self.assertEqual(self.feedback(X, y, None), (False, "your answer: not attempted yet.\n"))
        ok, text = self.feedback(X, y, [1.1, 1.6])
        self.assertTrue(ok and "correct" in text)
        ok, text = self.feedback(X, y, [0.0, 1.6])
        self.assertFalse(ok)
        self.assertIn("intercept", text)
        ok, text = self.feedback(X, y, [1.1])
        self.assertIn("expected 2 coefficients", text)
        ok, text = self.feedback(X, y, [np.inf, 1])
        self.assertIn("blew up", text)


class PublicSuitability(unittest.TestCase):
    def test_no_personal_paths_or_addresses_in_courses_or_templates(self):
        pattern = re.compile(r"(/Users/\w|/home/\w|[A-Za-z]:\\Users\\|[\w.+-]+@[\w-]+\.[\w.]+)")
        for folder in ("courses", "templates"):
            for path in (ROOT / folder).rglob("*"):
                if path.is_file() and path.suffix in (".md", ".ipynb", ".qmd", ".txt", ".py"):
                    self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")), path)


if __name__ == "__main__":
    unittest.main()
