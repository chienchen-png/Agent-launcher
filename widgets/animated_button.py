from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, QEasingCurve, QPoint, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPolygon
from PySide6.QtWidgets import QPushButton

from .animations import lerp_color, scaled_duration


class AnimatedButton(QPushButton):
    COLORS = {
        "primary": (QColor("#1677FF"), QColor("#4096FF"), QColor("#0958D9"), QColor("#FFFFFF"), QColor("#1677FF")),
        "secondary": (QColor("#FFFFFF"), QColor("#E6F4FF"), QColor("#F5FAFF"), QColor("#1A1A1A"), QColor("#D9D9D9")),
        "text": (QColor(255, 255, 255, 0), QColor("#E6F4FF"), QColor("#E6F4FF"), QColor("#1677FF"), QColor(255, 255, 255, 0)),
        "danger": (QColor("#FFFFFF"), QColor("#FFF2F0"), QColor("#FFF2F0"), QColor("#FF4D4F"), QColor("#FF4D4F")),
        "success": (QColor("#52C41A"), QColor("#73D13D"), QColor("#389E0D"), QColor("#FFFFFF"), QColor("#52C41A")),
    }

    def __init__(self, text: str = "", variant: str = "primary", shine: bool = False, animation_factor: float = 1.0) -> None:
        super().__init__(text)
        self.variant = variant
        self.shine_enabled = shine
        self.animation_factor = animation_factor
        self._hover_progress = 0.0
        self._press_progress = 0.0
        self._shine_progress = -0.3
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(36)
        self.setMinimumWidth(100 if variant in {"primary", "success"} else 80)
        self.setMouseTracking(True)

    def get_hover_progress(self) -> float:
        return self._hover_progress

    def set_hover_progress(self, value: float) -> None:
        self._hover_progress = value
        self.update()

    hoverProgress = Property(float, get_hover_progress, set_hover_progress)

    def get_press_progress(self) -> float:
        return self._press_progress

    def set_press_progress(self, value: float) -> None:
        self._press_progress = value
        self.update()

    pressProgress = Property(float, get_press_progress, set_press_progress)

    def get_shine_progress(self) -> float:
        return self._shine_progress

    def set_shine_progress(self, value: float) -> None:
        self._shine_progress = value
        self.update()

    shineProgress = Property(float, get_shine_progress, set_shine_progress)

    def enterEvent(self, event) -> None:  # noqa: ANN001
        self._animate(b"hoverProgress", self._hover_progress, 1.0, 140)
        if self.shine_enabled and self.isEnabled():
            self.play_shine()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: ANN001
        self._animate(b"hoverProgress", self._hover_progress, 0.0, 140)
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: ANN001
        self._animate(b"pressProgress", self._press_progress, 1.0, 90)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: ANN001
        self._animate(b"pressProgress", self._press_progress, 0.0, 90)
        super().mouseReleaseEvent(event)

    def play_shine(self) -> None:
        self._animate(b"shineProgress", -0.3, 1.3, 900, QEasingCurve.InOutSine)

    def _animate(self, prop: bytes, start: float, end: float, duration: int, curve=QEasingCurve.OutQuad) -> None:  # noqa: ANN001
        if self.animation_factor <= 0:
            getattr(self, f"set_{prop.decode()}" if False else "update")()
            setattr(self, "_" + prop.decode().replace("Progress", "_progress"), end)
            self.update()
            return
        animation = QPropertyAnimation(self, prop, self)
        animation.setStartValue(start)
        animation.setEndValue(end)
        animation.setDuration(scaled_duration(duration, self.animation_factor))
        animation.setEasingCurve(curve)
        animation.start(QPropertyAnimation.DeleteWhenStopped)

    def paintEvent(self, event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(1, 1 + int(self._press_progress), -1, -1 + int(self._press_progress))
        radius = 8

        default_bg, hover_bg, pressed_bg, text_color, border_color = self.COLORS.get(self.variant, self.COLORS["primary"])
        if not self.isEnabled():
            bg = QColor("#D9D9D9")
            text = QColor("#BFBFBF")
            border = QColor("#D9D9D9")
        else:
            bg = lerp_color(default_bg, hover_bg, self._hover_progress)
            bg = lerp_color(bg, pressed_bg, self._press_progress)
            text = text_color
            border = lerp_color(border_color, QColor("#1677FF"), self._hover_progress) if self.variant != "primary" else bg

        if self.variant in {"primary", "success"} and self.isEnabled():
            gradient = QLinearGradient(rect.topLeft(), rect.topRight())
            gradient.setColorAt(0, bg)
            gradient.setColorAt(1, QColor("#4096FF") if self.variant == "primary" else QColor("#73D13D"))
            painter.setBrush(gradient)
        else:
            painter.setBrush(bg)
        painter.setPen(QPen(border, 1))
        painter.drawRoundedRect(rect, radius, radius)

        if self.shine_enabled and self.variant in {"primary", "success"} and self.isEnabled():
            shine_x = int((self.width() + 80) * self._shine_progress) - 40
            highlight = QPolygon([
                QPoint(shine_x - 18, rect.top()),
                QPoint(shine_x + 18, rect.top()),
                QPoint(shine_x + 48, rect.bottom()),
                QPoint(shine_x + 12, rect.bottom()),
            ])
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(255, 255, 255, 76))
            painter.drawPolygon(highlight)

        painter.setPen(text)
        painter.drawText(rect, Qt.AlignCenter, self.text())
