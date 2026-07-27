from __future__ import annotations

import shutil
import subprocess
import sys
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
    icon = ROOT / "assets" / "icon.ico"
    command = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--icon", str(icon),
        "--name",
        "FinanceReconAgentLauncher",
        "--add-data",
        f"{ROOT / 'assets'};assets",
        "--add-data",
        f"{ROOT / 'Agents'};Agents",
        "--add-data",
        f"{ROOT / 'Installers'};Installers",
        "--collect-all", "core",
        "--collect-all", "pages",
        "--collect-all", "widgets",
        str(ENTRY),
    ]
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
