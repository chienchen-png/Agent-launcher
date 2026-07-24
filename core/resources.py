from __future__ import annotations

import shutil
from pathlib import Path

from .paths import (
    AGENTS_SOURCE_DIR,
    INSTALLERS_DIR,
    PYTHON_MSIX,
    SOURCE_PYTHON_MSIX,
    SOURCE_VSCODE_INSTALLER,
    TEMPLATES_DIR,
    VSCODE_INSTALLER,
)

IGNORED_TEMPLATE_NAMES = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
}


def copy_directory(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*IGNORED_TEMPLATE_NAMES))


def ensure_resources() -> list[str]:
    """首次运行时将 Agents/ 下所有智能体同步到 Templates/，并复制安装包。"""
    messages: list[str] = []
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    INSTALLERS_DIR.mkdir(parents=True, exist_ok=True)

    # ── 遍历 Agents/ 下每一个子目录，同步到 Templates/ ──
    if AGENTS_SOURCE_DIR.exists():
        for agent_dir in sorted(AGENTS_SOURCE_DIR.iterdir()):
            if not agent_dir.is_dir() or agent_dir.name.startswith("."):
                continue
            readme = agent_dir / "README.md"
            if not readme.exists():
                continue
            dst = TEMPLATES_DIR / agent_dir.name
            if not dst.exists():
                copy_directory(agent_dir, dst)
                messages.append(f"已同步 Agent 模板: {agent_dir.name}")

    # ── 安装包 ──
    if SOURCE_VSCODE_INSTALLER.exists() and not VSCODE_INSTALLER.exists():
        shutil.copy2(SOURCE_VSCODE_INSTALLER, VSCODE_INSTALLER)
        messages.append(f"已复制 VS Code 安装包: {VSCODE_INSTALLER.name}")

    if SOURCE_PYTHON_MSIX.exists() and not PYTHON_MSIX.exists():
        shutil.copy2(SOURCE_PYTHON_MSIX, PYTHON_MSIX)
        messages.append(f"已复制 Python 安装包: {PYTHON_MSIX.name}")

    return messages
