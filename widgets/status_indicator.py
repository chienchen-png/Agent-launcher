from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from .animations import lerp_color, scaled_duration


class StatusIndicator(QWidget):
    COLORS = {
        "success": QColor("#52C41A"),
        "warning": QColor("#FA8C16"),
        "error": QColor("#FF4D4F"),
    }

    def __init__(self, text: str = "待检测", state: str = "warning", animation_factor: float = 1.0) -> None:
        super().__init__()
        self.animation_factor = animation_factor
        self.state = state
        self._progress = 1.0
        self.from_color = self.COLORS[state]
        self.to_color = self.COLORS[state]
        self.dot = QLabel()
        self.dot.setFixedSize(8, 8)
        self.label = QLabel(text)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self.dot)
        layout.addWidget(self.label)
        layout.addStretch()
        self._refresh()

    def get_progress(self) -> float:
        return self._progress

    def set_progress(self, value: float) -> None:
        self._progress = value
        self._refresh()

    progress = Property(float, get_progress, set_progress)

    def set_state(self, state: str, text: str) -> None:
        self.from_color = lerp_color(self.from_color, self.to_color, self._progress)
        self.to_color = self.COLORS[state]
        self.state = state
        self.label.setText(text)
        if self.animation_factor <= 0:
            self._progress = 1.0
            self._refresh()
            return
        animation = QPropertyAnimation(self, b"progress", self)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setDuration(scaled_duration(140, self.animation_factor))
        animation.setEasingCurve(QEasingCurve.OutQuad)
        animation.start(QPropertyAnimation.DeleteWhenStopped)

    def _refresh(self) -> None:
        color = lerp_color(self.from_color, self.to_color, self._progress).name()
        self.dot.setStyleSheet(f"background: {color}; border-radius: 4px;")
        self.label.setStyleSheet(f"color: {color}; font-size: 12px;")
