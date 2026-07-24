from __future__ import annotations

import shutil

from .paths import (
    INSTALLERS_DIR,
    PYTHON_MSIX,
    SOURCE_PYTHON_MSIX,
    SOURCE_VSCODE_INSTALLER,
    VSCODE_INSTALLER,
)


def ensure_resources() -> list[str]:
    """首次运行时复制离线安装包到 Installers/。"""
    messages: list[str] = []
    INSTALLERS_DIR.mkdir(parents=True, exist_ok=True)

    if SOURCE_VSCODE_INSTALLER.exists() and not VSCODE_INSTALLER.exists():
        shutil.copy2(SOURCE_VSCODE_INSTALLER, VSCODE_INSTALLER)
        messages.append(f"已复制 VS Code 安装包: {VSCODE_INSTALLER.name}")

    if SOURCE_PYTHON_MSIX.exists() and not PYTHON_MSIX.exists():
        shutil.copy2(SOURCE_PYTHON_MSIX, PYTHON_MSIX)
        messages.append(f"已复制 Python 安装包: {PYTHON_MSIX.name}")

    return messages
