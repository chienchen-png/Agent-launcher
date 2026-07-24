from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
    QPushButton, QVBoxLayout, QWidget,
)

from core.config_manager import ConfigManager
from pages.about_page import AboutPage
from pages.config_setup_page import ConfigSetupPage
from pages.deploy_page import DeployPage
from pages.welcome_page import WelcomePage
from widgets.animated_stack import AnimatedStackedWidget
from widgets.nav_bar import NavBar


class TitleBar(QFrame):
    refresh_requested = Signal()

    def __init__(self, window: QWidget) -> None:
        super().__init__()
        self.window = window
        self.drag_position: QPoint | None = None
        self.setObjectName("TitleBar")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 10, 0)
        layout.setSpacing(6)
        title = QLabel("Agent Launcher（智能体部署工作台）")
        title.setObjectName("WindowTitle")
        refresh = QPushButton("↻")
        minimize = QPushButton("−")
        close = QPushButton("✕")
        refresh.setObjectName("WindowControl")
        minimize.setObjectName("WindowControl")
        close.setObjectName("CloseControl")
        refresh.setToolTip("刷新界面，回到初始状态")
        refresh.clicked.connect(self.refresh_requested.emit)
        minimize.clicked.connect(window.showMinimized)
        close.clicked.connect(window.close)
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(refresh)
        layout.addWidget(minimize)
        layout.addWidget(close)

    def mousePressEvent(self, event) -> None:  # noqa: ANN001
        if event.button() == Qt.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: ANN001
        if event.buttons() == Qt.LeftButton and self.drag_position is not None:
            self.window.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()


class MainWindow(QWidget):
    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config = config
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(1080, 680)
        self.resize(1180, 720)
        self.setObjectName("RootWindow")

        animation_factor = config.animation_factor()
        shine_enabled = config.button_shine_enabled()

        # 外层留出 6px 给圆角边框呼吸空间
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)
        outer.setSpacing(0)

        # 内层容器——真正的视觉窗口，带圆角和边框
        container = QFrame()
        container.setObjectName("WindowContainer")

        # 微投影增加立体感
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 30))
        container.setGraphicsEffect(shadow)
        inner_root = QVBoxLayout(container)
        inner_root.setContentsMargins(0, 0, 0, 0)
        inner_root.setSpacing(0)
        self.title_bar = TitleBar(self)
        inner_root.addWidget(self.title_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.nav = NavBar()
        self.stack = AnimatedStackedWidget(animation_factor)
        self.animation_factor = animation_factor
        self.shine_enabled = shine_enabled
        self._build_pages()
        body.addWidget(self.nav)
        body.addWidget(self.stack, 1)
        inner_root.addLayout(body, 1)

        outer.addWidget(container)

        self.nav.page_requested.connect(self.goto_page)
        self._wire_signals()
        self.title_bar.refresh_requested.connect(self._refresh_all)

    def goto_page(self, index: int) -> None:
        self.nav.set_active(index)
        self.stack.slide_to(index)

    # ── 内部辅助 ──────────────────────────────────────────────
    def _build_pages(self) -> None:
        """（重新）创建三个页面并加入 stack。"""
        # 清空旧页面
        while self.stack.count():
            w = self.stack.widget(0)
            self.stack.removeWidget(w)
            w.deleteLater()
        self.pages = [
            WelcomePage(self.animation_factor, self.shine_enabled),
            ConfigSetupPage(self.config, self.animation_factor, self.shine_enabled),
            DeployPage(self.config, self.animation_factor, self.shine_enabled),
            AboutPage(self.animation_factor),
        ]
        for page in self.pages:
            self.stack.addWidget(page)

    def _wire_signals(self) -> None:
        """连接页面间跳转信号。"""
        self.pages[0].next_requested.connect(lambda: self.goto_page(1))
        self.pages[1].next_requested.connect(lambda: self.goto_page(2))
        self.pages[2].back_requested.connect(lambda: self.goto_page(1))

    def _refresh_all(self) -> None:
        """刷新——清空用户配置、销毁全部页面并重建，回到首页。"""
        self.config.reset_config()
        self._build_pages()
        self._wire_signals()
        self.nav.set_active(0)
        self.stack.setCurrentIndex(0)
