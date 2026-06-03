from __future__ import annotations

import os
import subprocess
import sys
import threading
import venv
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"


def _venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def ensure_venv() -> Path:
    python_path = _venv_python()
    if python_path.exists():
        return python_path

    print("Yerel .venv olusturuluyor...")
    builder = venv.EnvBuilder(with_pip=True, clear=False, upgrade=False)
    builder.create(VENV_DIR)
    return python_path


def main() -> None:
    python_path = ensure_venv()

    if Path(sys.executable).resolve() != python_path.resolve():
        subprocess.run([str(python_path), str(ROOT / "run.py"), "--inside-venv"], check=True)
        return

    from app.server import run_server

    threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:8765")).start()
    run_server()


if __name__ == "__main__":
    main()
