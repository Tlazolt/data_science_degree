"""What every course notebook needs before its first lesson cell. Standard library only.

The setup cell at the top of each notebook imports this module and calls
``setup()``. That one call:

- finds the repository root and the course folder from the notebook's location,
  so every path in a lesson is relative and works on Windows, macOS, Linux and Colab;
- checks the course's ``requirements.txt``: in Colab it installs what is missing,
  elsewhere it stops with the pip command to run;
- fixes the random seeds (``random``, NumPy, and PyTorch if it is already imported);
- chooses the CPU unless a GPU is asked for and available;
- reads ``data/SOURCES.md`` so ``lesson.data("file.csv")`` returns a checked path,
  downloading a listed file first if it isn't on disk.

The data folder defaults to the course's ``data/``. Set the environment variable
``COURSE_DATA_DIR`` to keep large files elsewhere (for example a Google Drive folder).
"""
from __future__ import annotations

import hashlib
import importlib
import importlib.util
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_SEED = 2027
# pip name -> import name, where the two differ
IMPORT_NAMES = {
    "scikit-learn": "sklearn",
    "pillow": "PIL",
    "pyyaml": "yaml",
    "opencv-python": "cv2",
    "python-dateutil": "dateutil",
    "beautifulsoup4": "bs4",
}


def in_colab() -> bool:
    return "google.colab" in sys.modules


# ---------------------------------------------------------------- packages

def read_requirements(path) -> list[tuple[str, str]]:
    """(name, full specifier) for each package line, skipping comments and pip options."""
    found = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        name = re.split(r"[<>=!~;\[\s]", line, maxsplit=1)[0]
        found.append((name, line))
    return found


def import_name(package: str) -> str:
    return IMPORT_NAMES.get(package.lower(), package.lower().replace("-", "_"))


def missing_packages(path) -> list[tuple[str, str]]:
    return [(name, spec) for name, spec in read_requirements(path)
            if importlib.util.find_spec(import_name(name)) is None]


def ensure_packages(path, install: bool | None = None) -> list[str]:
    """Install missing requirements in Colab; elsewhere raise with the command to run."""
    todo = missing_packages(path)
    if not todo:
        return []
    install = in_colab() if install is None else install
    names = ", ".join(name for name, _ in todo)
    if not install:
        raise ImportError(f"missing {names}. Install them with:  "
                          f"python -m pip install -r \"{path}\"")
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", *(s for _, s in todo)],
                   check=True)
    importlib.invalidate_caches()
    return [name for name, _ in todo]


# ---------------------------------------------------------------- randomness and devices

def seed_everything(seed: int = DEFAULT_SEED):
    """Seed every generator a lesson is likely to use; return a NumPy Generator if NumPy is there."""
    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)   # reaches subprocesses only
    torch = sys.modules.get("torch")
    if torch is not None:
        torch.manual_seed(seed)
    try:
        import numpy as np
    except ImportError:
        return random.Random(seed)
    np.random.seed(seed)                        # for libraries that still use the global state
    return np.random.default_rng(seed)


def device(prefer_gpu: bool = False) -> str:
    """'cuda' only when asked for and available. Core lessons run on 'cpu'."""
    if prefer_gpu and importlib.util.find_spec("torch") is not None:
        import torch
        if torch.cuda.is_available():
            return "cuda"
    return "cpu"


# ---------------------------------------------------------------- data

def sha256(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_sources(path) -> dict[str, dict[str, str]]:
    """file name -> row (keyed by lower-case column header) from the table in SOURCES.md."""
    rows, header = {}, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip().strip("`").strip() for cell in line.strip("|").split("|")]
        if header is None:
            header = [cell.lower() for cell in cells]
            continue
        if all(set(cell) <= set("-: ") for cell in cells):
            continue                            # the |---|---| line
        row = dict(zip(header, cells))
        if row.get("file"):
            rows[row["file"]] = row
    return rows


def fetch_checked(name: str, data_dir, sources_file, opener=urllib.request.urlopen) -> Path:
    """Path to data_dir/name after checking its SHA-256 against SOURCES.md.

    A listed file that isn't on disk is downloaded from its https Download link
    first. A file that isn't listed, or whose checksum differs, is refused.
    """
    rows = read_sources(sources_file)
    if name not in rows:
        raise ValueError(f"{name} is not listed in {Path(sources_file).name}")
    row = rows[name]
    expected = row.get("sha-256", "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError(f"{name} has no SHA-256 in {Path(sources_file).name}")
    path = Path(data_dir) / name
    if not path.exists():
        url = row.get("download", "")
        if not url.startswith("https://"):
            raise FileNotFoundError(f"{name} is not in {data_dir}. Get it from: {row.get('source', '?')}")
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".part")
        with opener(url, timeout=120) as response, open(partial, "wb") as handle:
            shutil.copyfileobj(response, handle)
        if sha256(partial) != expected:
            partial.unlink()
            raise ValueError(f"the download of {name} does not match its SHA-256; nothing was kept")
        partial.replace(path)
    if sha256(path) != expected:
        raise ValueError(f"{name} does not match the SHA-256 in {Path(sources_file).name}")
    return path


# ---------------------------------------------------------------- the lesson

def find_root(start=None) -> Path:
    start = Path(start or Path.cwd()).resolve()
    for folder in (start, *start.parents):
        if (folder / "tools" / "coursekit.py").is_file() and (folder / "courses").is_dir():
            return folder
    raise FileNotFoundError("not inside the course repository; open the notebook from its own folder")


@dataclass
class Lesson:
    root: Path
    course_dir: Path
    lesson_dir: Path
    data_dir: Path
    seed: int
    rng: object
    device: str
    in_colab: bool = field(default_factory=in_colab)

    def data(self, name: str) -> Path:
        return fetch_checked(name, self.data_dir, self.course_dir / "data" / "SOURCES.md")

    def figure(self, name: str) -> Path:
        folder = self.lesson_dir / "figures"
        folder.mkdir(exist_ok=True)
        return folder / name


def setup(seed: int = DEFAULT_SEED, prefer_gpu: bool = False, here=None, install: bool | None = None) -> Lesson:
    here = Path(here or Path.cwd()).resolve()
    root = find_root(here)
    parts = here.relative_to(root).parts
    if len(parts) < 2 or parts[0] != "courses":
        raise FileNotFoundError(f"{here} is not inside a course folder (courses/<course>/...)")
    course_dir = root / "courses" / parts[1]
    ensure_packages(course_dir / "requirements.txt", install=install)
    data_dir = Path(os.environ.get("COURSE_DATA_DIR") or course_dir / "data")
    lesson = Lesson(root=root, course_dir=course_dir, lesson_dir=here, data_dir=data_dir,
                    seed=seed, rng=seed_everything(seed), device=device(prefer_gpu))
    versions = [f"Python {platform.python_version()}"]
    for name, _ in read_requirements(course_dir / "requirements.txt"):
        module = sys.modules.get(import_name(name)) or importlib.import_module(import_name(name))
        versions.append(f"{name} {getattr(module, '__version__', '?')}")
    where = "Colab" if lesson.in_colab else platform.system()
    print(f"{where} | {' | '.join(versions)} | seed {seed} | {lesson.device}")
    return lesson
