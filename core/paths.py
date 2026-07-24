from __future__ import annotations

import sys
from pathlib import Path

APP_NAME = "Agent Launcher"
AGENT_NAME = "Finance Recon Agent"
AGENT_VERSION = "v2.3"


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


ROOT_DIR = app_root()
CONFIG_DIR = ROOT_DIR / "config"
CONFIG_FILE = CONFIG_DIR / "settings.json"
LOG_DIR = ROOT_DIR / "log"
ASSETS_DIR = ROOT_DIR / "assets"
STYLE_FILE = ASSETS_DIR / "style.qss"
ICON_FILE = ASSETS_DIR / "icon.ico"
TEMPLATES_DIR = ROOT_DIR / "Templates"
AGENT_TEMPLATE_DIR = TEMPLATES_DIR / AGENT_NAME
INSTALLERS_DIR = ROOT_DIR / "Installers"
VSCODE_INSTALLER = INSTALLERS_DIR / "VSCodeUserSetup-x64-1.129.1.exe"
PYTHON_MSIX = INSTALLERS_DIR / "python-manager-26.3 (1).msix"

SOURCE_ROOT = ROOT_DIR.parent
AGENTS_SOURCE_DIR = ROOT_DIR / "Agents"              # 所有 Agent 源码集中存放
SOURCE_AGENT_DIR = AGENTS_SOURCE_DIR / AGENT_NAME   # 当前 Agent（兼容旧引用）
SOURCE_VSCODE_INSTALLER = SOURCE_ROOT / "VSCodeUserSetup-x64-1.129.1.exe"
SOURCE_PYTHON_MSIX = SOURCE_ROOT / "python-manager-26.3 (1).msix"
