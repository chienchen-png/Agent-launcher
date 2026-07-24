from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from core.config_manager import ConfigManager
from core.resources import ensure_resources
from main_window import MainWindow
from pages.login_page import LoginPage


def load_stylesheet(app: QApplication) -> None:
    style_path = Path(__file__).resolve().parent / "assets" / "style.qss"
    if style_path.exists():
        app.setStyleSheet(style_path.read_text(encoding="utf-8"))


def main() -> int:
    ensure_resources()
    app = QApplication(sys.argv)
    app.setApplicationName("Agent Launcher")
    app.setWindowIcon(QIcon())
    load_stylesheet(app)

    # 登录验证
    login = LoginPage()
    if login.exec() != LoginPage.Accepted:
        return 0

    window = MainWindow(ConfigManager())
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
