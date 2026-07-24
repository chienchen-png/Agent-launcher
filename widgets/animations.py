from __future__ import annotations

from PySide6.QtCore import QEasingCurve, Property, QPropertyAnimation
from PySide6.QtGui import QColor


def scaled_duration(ms: int, factor: float) -> int:
    if factor <= 0:
        return 0
    return max(1, int(ms * factor))


def lerp_color(start: QColor, end: QColor, progress: float) -> QColor:
    progress = max(0.0, min(1.0, progress))
    return QColor(
        int(start.red() + (end.red() - start.red()) * progress),
        int(start.green() + (end.green() - start.green()) * progress),
        int(start.blue() + (end.blue() - start.blue()) * progress),
        int(start.alpha() + (end.alpha() - start.alpha()) * progress),
    )


def animate_float(target: object, prop: bytes, start: float, end: float, duration: int) -> QPropertyAnimation:
    animation = QPropertyAnimation(target, prop)
    animation.setStartValue(start)
    animation.setEndValue(end)
    animation.setDuration(duration)
    animation.setEasingCurve(QEasingCurve.OutCubic)
    animation.start(QPropertyAnimation.DeleteWhenStopped)
    return animation
