from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation
from PySide6.QtWidgets import QGraphicsOpacityEffect, QStackedWidget

from .animations import scaled_duration


class AnimatedStackedWidget(QStackedWidget):
    def __init__(self, animation_factor: float = 1.0) -> None:
        super().__init__()
        self.animation_factor = animation_factor

    def slide_to(self, index: int) -> None:
        if index == self.currentIndex() or index < 0 or index >= self.count():
            return
        if self.animation_factor <= 0:
            self.setCurrentIndex(index)
            return

        target = self.widget(index)
        self.setCurrentIndex(index)

        effect = QGraphicsOpacityEffect(target)
        target.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", target)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setDuration(scaled_duration(200, self.animation_factor))
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.finished.connect(lambda: target.setGraphicsEffect(None))
        anim.start(QPropertyAnimation.DeleteWhenStopped)
