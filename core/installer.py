from __future__ import annotations

import subprocess
from pathlib import Path

from .paths import PYTHON_MSIX, VSCODE_INSTALLER


class InstallerError(RuntimeError):
    pass


def install_vscode() -> None:
    if not VSCODE_INSTALLER.exists():
        raise InstallerError(f"未找到 VS Code 安装包: {VSCODE_INSTALLER}")
    subprocess.run(
        [
            str(VSCODE_INSTALLER),
            "/VERYSILENT",
            "/SUPPRESSMSGBOXES",
            "/NORESTART",
            "/MERGETASKS=!runcode",
        ],
        check=True,
        timeout=300,
    )


def install_python_msix() -> None:
    if not PYTHON_MSIX.exists():
        raise InstallerError(f"未找到 Python 安装包: {PYTHON_MSIX}")
    command = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        f"Add-AppxPackage -Path '{str(PYTHON_MSIX)}'",
    ]
    subprocess.run(command, check=True, timeout=60)
