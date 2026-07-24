from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import QProgressBar

from .animations import scaled_duration


class AnimatedProgressBar(QProgressBar):
    def __init__(self, animation_factor: float = 1.0) -> None:
        super().__init__()
        self.animation_factor = animation_factor
        self.setRange(0, 100)
        self.setValue(0)
        self.setTextVisible(True)

    def set_smooth_value(self, value: int) -> None:
        value = max(0, min(100, value))
        if self.animation_factor <= 0:
            self.setValue(value)
            return
        animation = QPropertyAnimation(self, b"value", self)
        animation.setStartValue(self.value())
        animation.setEndValue(value)
        animation.setDuration(scaled_duration(260, self.animation_factor))
        animation.setEasingCurve(QEasingCurve.OutCubic)
        animation.start(QPropertyAnimation.DeleteWhenStopped)
