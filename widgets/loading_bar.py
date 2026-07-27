from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, QEasingCurve, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QWidget

from .animations import scaled_duration


class LoadingBar(QWidget):
    """一条流畅的渐变进度条——哪怕检测很快也会播完动画，提升体验感。"""

    def __init__(self, animation_factor: float = 1.0) -> None:
        super().__init__()
        self.animation_factor = animation_factor
        self._progress = 0.0
        self._target = 0.0
        self._finished = False
        self._delay_timer: QTimer | None = None
        self._indeterminate_anim: QPropertyAnimation | None = None
        self.setFixedHeight(3)
        self.setVisible(False)

    # ── animated property ──────────────────────────────────────────
    def get_progress(self) -> float:
        return self._progress

    def set_progress(self, value: float) -> None:
        self._progress = value
        self.update()

    progress = Property(float, get_progress, set_progress)

    # ── public API ──────────────────────────────────────────────────
    def start(self, min_duration_ms: int = 1000) -> None:
        """开始加载：先动画到 85%，等外部调用 finish() 时冲过终点。"""
        self._finished = False
        self._target = 0.0
        self._progress = 0.0
        self.setVisible(True)
        self._animate_to(0.85, int(min_duration_ms * 0.85))

    def finish(self, min_duration_ms: int = 400) -> None:
        """完成加载：从当前进度冲到 100%。"""
        if self._finished:
            return
        self._finished = True
        # 如果正在进行不确定进度动画，先停掉
        if self._indeterminate_anim and self._indeterminate_anim.state() == QPropertyAnimation.Running:
            self._indeterminate_anim.stop()
            self._indeterminate_anim = None
        remaining = 1.0 - self._progress
        dur = max(scaled_duration(int(min_duration_ms * remaining), self.animation_factor), 80)
        self._animate_to(1.0, dur, on_done=self._hide_after)

    def start_indeterminate(self) -> None:
        """不确定进度模式：来回扫动动画，适用安装、下载等无法预知时长的长任务。
        调用 finish() 后自动停止并冲到 100%。"""
        self._finished = False
        self._progress = 0.05
        self.setVisible(True)
        if self.animation_factor <= 0:
            self._progress = 0.85
            self.update()
            return
        self._indeterminate_anim = QPropertyAnimation(self, b"progress", self)
        self._indeterminate_anim.setStartValue(0.05)
        self._indeterminate_anim.setKeyValueAt(0.5, 0.85)
        self._indeterminate_anim.setEndValue(0.05)
        self._indeterminate_anim.setDuration(2200)
        self._indeterminate_anim.setLoopCount(-1)
        self._indeterminate_anim.setEasingCurve(QEasingCurve.InOutCubic)
        self._indeterminate_anim.start()

    def _animate_to(self, target: float, duration: int, on_done: object = None) -> None:
        if self.animation_factor <= 0:
            self._progress = target
            self.update()
            if on_done:
                on_done()
            return
        animation = QPropertyAnimation(self, b"progress", self)
        animation.setStartValue(self._progress)
        animation.setEndValue(target)
        animation.setDuration(max(1, duration))
        animation.setEasingCurve(QEasingCurve.InOutCubic)
        if on_done:
            animation.finished.connect(on_done)
        animation.start(QPropertyAnimation.DeleteWhenStopped)

    def _hide_after(self) -> None:
        """动画完成后稍作停留再隐藏。"""
        self._delay_timer = QTimer(self)
        self._delay_timer.setSingleShot(True)
        self._delay_timer.timeout.connect(lambda: self.setVisible(False))
        self._delay_timer.start(200)

    # ── paint ───────────────────────────────────────────────────────
    def paintEvent(self, event) -> None:  # noqa: ANN001
        if self._progress <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        radius = rect.height() / 2

        # 背景轨道
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#E8E8E8"))
        painter.drawRoundedRect(rect, radius, radius)

        # 渐变进度条
        fill_width = int(rect.width() * self._progress)
        if fill_width < radius * 2:
            fill_width = int(radius * 2)
        fill_rect = rect.adjusted(0, 0, fill_width - rect.width(), 0)
        gradient = QLinearGradient(0, 0, rect.width(), 0)
        gradient.setColorAt(0, QColor("#1677FF"))
        gradient.setColorAt(1, QColor("#69B1FF"))
        painter.setBrush(gradient)
        painter.drawRoundedRect(fill_rect, radius, radius)
        painter.end()
