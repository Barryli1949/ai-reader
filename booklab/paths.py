from __future__ import annotations

import os
from pathlib import Path


def project_root() -> Path:
    return Path(os.environ.get("BOOKLAB_ROOT", Path(__file__).resolve().parents[1])).resolve()


def uploads_dir() -> Path:
    path = project_root() / "uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


def outputs_dir() -> Path:
    path = project_root() / "outputs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def static_dir() -> Path:
    return project_root() / "static"

