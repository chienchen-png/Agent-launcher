from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect

from .animations import scaled_duration


class AnimatedCard(QFrame):
    def __init__(self, animation_factor: float = 1.0) -> None:
        super().__init__()
        self.setObjectName("animatedCard")
        self.animation_factor = animation_factor
        self._hover_progress = 0.0
        self._selected = False
        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(6)
        self.shadow.setOffset(0, 1)
        self.shadow.setColor(QColor(0, 0, 0, 15))
        self.setGraphicsEffect(self.shadow)
        self.setMouseTracking(True)
        self._refresh_style()

    @property
    def selected(self) -> bool:
        return self._selected

    @selected.setter
    def selected(self, value: bool) -> None:
        self._selected = value
        self._refresh_style()

    def get_hover_progress(self) -> float:
        return self._hover_progress

    def set_hover_progress(self, value: float) -> None:
        self._hover_progress = value
        self.shadow.setBlurRadius(6 + 6 * value)
        self.shadow.setOffset(0, 1 + 3 * value)
        self.shadow.setColor(QColor(0, 0, 0, int(15 + 5 * value)))
        self._refresh_style()

    hoverProgress = Property(float, get_hover_progress, set_hover_progress)

    def enterEvent(self, event) -> None:  # noqa: ANN001
        self._animate(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: ANN001
        self._animate(0.0)
        super().leaveEvent(event)

    def _animate(self, end: float) -> None:
        if self.animation_factor <= 0:
            self.set_hover_progress(end)
            return
        animation = QPropertyAnimation(self, b"hoverProgress", self)
        animation.setStartValue(self._hover_progress)
        animation.setEndValue(end)
        animation.setDuration(scaled_duration(180, self.animation_factor))
        animation.setEasingCurve(QEasingCurve.OutCubic)
        animation.start(QPropertyAnimation.DeleteWhenStopped)

    def _refresh_style(self) -> None:
        if self._selected:
            self.setStyleSheet(
                "QFrame#animatedCard { background: #F5FAFF; border: 1.5px solid #1677FF; border-radius: 14px; }"
            )
        else:
            self.setStyleSheet(
                "QFrame#animatedCard { background: #FFFFFF; border: 1.5px solid transparent; border-radius: 14px; }"
            )
