#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
import sys
import time
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"


def bin_path(name: str) -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / f"{name}.exe"
    return VENV / "bin" / name


def ensure_venv() -> None:
    python = bin_path("python")
    if not python.exists():
        print("Creating local virtual environment...")
        venv.EnvBuilder(with_pip=True).create(VENV)
    stamp = VENV / ".booklab-installed"
    req = ROOT / "requirements.txt"
    if not stamp.exists() or stamp.stat().st_mtime < req.stat().st_mtime:
        print("Installing dependencies...")
        subprocess.check_call([str(python), "-m", "pip", "install", "-r", str(req)])
        stamp.write_text(str(time.time()), encoding="utf-8")


def load_dotenv(env: dict[str, str]) -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def main() -> int:
    ensure_venv()
    python = bin_path("python")
    env = os.environ.copy()
    load_dotenv(env)
    env["BOOKLAB_OPEN_BROWSER"] = "1"
    env["BOOKLAB_ROOT"] = str(ROOT)
    print("Starting BookLab AI Reader...")
    process = subprocess.Popen([str(python), "-m", "booklab.server"], cwd=ROOT, env=env)
    try:
        # The app opens the browser after uvicorn binds to a real port.
        process.wait()
    except KeyboardInterrupt:
        process.terminate()
    return process.returncode or 0


if __name__ == "__main__":
    raise SystemExit(main())
