from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from core.resources import ensure_resources

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "main.py"
DIST = ROOT / "dist"
BUILD = ROOT / "build"


def main() -> int:
    ensure_resources()
    for path in (DIST, BUILD):
        if path.exists():
            shutil.rmtree(path)
    command = [
        "pyinstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name",
        "FinanceReconAgentLauncher",
        "--add-data",
        f"{ROOT / 'assets'};assets",
        "--add-data",
        f"{ROOT / 'Templates'};Templates",
        "--add-data",
        f"{ROOT / 'Installers'};Installers",
        str(ENTRY),
    ]
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
