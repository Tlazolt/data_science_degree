import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_courses  # noqa: E402
import new_course  # noqa: E402


def copy_repo():
    """A scratch copy of the repository's courses/ folder."""
    root = Path(tempfile.mkdtemp())
    shutil.copytree(ROOT / "courses" / "_template", root / "courses" / "_template",
                    ignore=shutil.ignore_patterns("figures"))
    return root


class Template(unittest.TestCase):
    def test_template_passes(self):
        root = copy_repo()
        self.assertEqual(check_courses.check_course(root / "courses" / "_template", root), [])

    def test_new_course_fills_the_name_and_passes(self):
        root = copy_repo()
        target = new_course.create("numerical-optimization", 'Numerical "optimization"', root)
        self.assertEqual(check_courses.check_course(target, root), [])
        notebook = json.loads((target / "notebook.ipynb").read_text())
        self.assertIn("Numerical 'optimization'", "".join(notebook["cells"][0]["source"]))
        self.assertNotIn("{{course}}", (target / "article.md").read_text())
        with self.assertRaises(FileExistsError):
            new_course.create("numerical-optimization", "Again", root)
        with self.assertRaises(ValueError):
            new_course.create("Bad Name", "Bad", root)


class Problems(unittest.TestCase):
    def setUp(self):
        self.root = copy_repo()
        self.course = self.root / "courses" / "_template"

    def problems(self):
        return "\n".join(check_courses.check_course(self.course, self.root))

    def test_saved_output_is_refused(self):
        path = self.course / "notebook.ipynb"
        nb = json.loads(path.read_text())
        code = next(c for c in nb["cells"] if c["cell_type"] == "code")
        code["outputs"] = [{"output_type": "stream", "name": "stdout", "text": ["hi\n"]}]
        path.write_text(json.dumps(nb))
        self.assertIn("saved output", self.problems())

    def test_home_folder_path_is_refused(self):
        path = self.course / "notebook.ipynb"
        nb = json.loads(path.read_text())
        nb["cells"][2]["source"] = ["open('/Users/someone/Desktop/data.csv')\n"]
        path.write_text(json.dumps(nb))
        self.assertIn("home folder", self.problems())

    def test_unlisted_and_changed_data_are_refused(self):
        data = self.course / "data"
        (data / "a.csv").write_text("x\n1\n")
        self.assertIn("not listed", self.problems())
        digest = hashlib.sha256(b"something else").hexdigest()
        with (data / "SOURCES.md").open("a") as sources:
            sources.write(f"| a.csv | https://example.org | CC0 | 2027-01-02 | {digest} |\n")
        self.assertIn("SHA-256 differs", self.problems())
        right = hashlib.sha256((data / "a.csv").read_bytes()).hexdigest()
        (data / "SOURCES.md").write_text((data / "SOURCES.md").read_text().replace(digest, right))
        self.assertEqual(self.problems(), "")

    def test_long_dek_and_missing_files_are_refused(self):
        article = self.course / "article.md"
        article.write_text(article.read_text().replace(
            'dek: "One plain sentence', 'dek: "' + "x" * 130 + ' One plain sentence'))
        (self.course / "requirements.txt").unlink()
        problems = self.problems()
        self.assertIn("dek is", problems)
        self.assertIn("missing requirements.txt", problems)


if __name__ == "__main__":
    unittest.main()
