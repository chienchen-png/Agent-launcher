from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class NavBar(QFrame):
    page_requested = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("NavBar")
        self.buttons: list[QLabel] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 20, 18, 20)
        layout.setSpacing(10)

        title = QLabel("智能体部署工作台")
        title.setObjectName("AppLogo")
        subtitle = QLabel("Agent Launcher")
        subtitle.setObjectName("AppSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(22)

        for index, text in enumerate(["选择 Agent", "环境与配置", "部署执行", "关于软件"]):
            item = QLabel(text)
            item.setProperty("navItem", True)
            item.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
            item.setFixedHeight(42)
            item.mousePressEvent = self._make_click_handler(index)  # type: ignore[method-assign]
            self.buttons.append(item)
            layout.addWidget(item)

        layout.addStretch()
        footer = QLabel("v1.0.0")
        footer.setObjectName("NavFooter")
        layout.addWidget(footer)
        self.set_active(0)

    def set_active(self, index: int) -> None:
        for item_index, button in enumerate(self.buttons):
            button.setProperty("active", item_index == index)
            button.style().unpolish(button)
            button.style().polish(button)

    def _make_click_handler(self, index: int):  # noqa: ANN202
        def handler(event) -> None:  # noqa: ANN001
            self.page_requested.emit(index)
            event.accept()

        return handler
