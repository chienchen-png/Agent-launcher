from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "Agent Launcher"
AGENT_NAME = "Finance Recon Agent"
AGENT_VERSION = "v2.3"


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[1]


def _user_data_dir() -> Path:
    """用户数据目录 — frozen 时写入 %APPDATA%/AgentLauncher，避免 Program Files 权限问题。"""
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("APPDATA", os.environ.get("USERPROFILE", ".")))
        return base / APP_NAME
    return app_root()


ROOT_DIR = app_root()
USER_DATA_DIR = _user_data_dir()
CONFIG_DIR = USER_DATA_DIR / "config"
CONFIG_FILE = CONFIG_DIR / "settings.json"
LOG_DIR = USER_DATA_DIR / "log"
ASSETS_DIR = ROOT_DIR / "assets"
STYLE_FILE = ASSETS_DIR / "style.qss"
ICON_FILE = ASSETS_DIR / "icon.ico"
AGENTS_DIR = ROOT_DIR / "Agents"
INSTALLERS_DIR = ROOT_DIR / "Installers"
VSCODE_INSTALLER = INSTALLERS_DIR / "VSCodeUserSetup-x64-1.129.1.exe"
PYTHON_MSIX = INSTALLERS_DIR / "python-manager-26.3 (1).msix"

AGENT_SOURCE_DIR = AGENTS_DIR / AGENT_NAME

SOURCE_ROOT = ROOT_DIR.parent
SOURCE_VSCODE_INSTALLER = SOURCE_ROOT / "VSCodeUserSetup-x64-1.129.1.exe"
SOURCE_PYTHON_MSIX = SOURCE_ROOT / "python-manager-26.3 (1).msix"
