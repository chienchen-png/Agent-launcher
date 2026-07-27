from __future__ import annotations

import sys
import traceback
from datetime import datetime
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from core.config_manager import ConfigManager
from core.paths import ICON_FILE, LOG_DIR
from core.resources import ensure_resources
from main_window import MainWindow
from pages.login_page import LoginPage


def _crash_log(exc: BaseException) -> Path:
    """将未捕获异常写入日志文件并返回路径。"""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    crash_file = LOG_DIR / f"crash_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    crash_file.write_text(
        f"Agent Launcher 崩溃报告\n"
        f"时间: {datetime.now().isoformat()}\n"
        f"异常: {type(exc).__name__}: {exc}\n\n"
        f"详细堆栈:\n{traceback.format_exc()}",
        encoding="utf-8",
    )
    return crash_file


def load_stylesheet(app: QApplication) -> None:
    style_path = Path(__file__).resolve().parent / "assets" / "style.qss"
    if style_path.exists():
        app.setStyleSheet(style_path.read_text(encoding="utf-8"))


def main() -> int:
    try:
        ensure_resources()
        app = QApplication(sys.argv)
        app.setApplicationName("Agent Launcher")

        # 设置窗口图标
        if ICON_FILE.exists():
            app.setWindowIcon(QIcon(str(ICON_FILE)))

        load_stylesheet(app)

        # 登录验证
        login = LoginPage()
        if login.exec() != LoginPage.Accepted:
            return 0

        window = MainWindow(ConfigManager())
        window.show()
        return app.exec()
    except Exception as exc:
        log_path = _crash_log(exc)
        try:
            _app = QApplication(sys.argv) if not QApplication.instance() else QApplication.instance()
            QMessageBox.critical(
                None, "启动失败",
                f"程序启动时发生错误：\n\n{exc}\n\n详细日志已保存到:\n{log_path}",
            )
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
