from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtWidgets import (
    QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget,
)


class PdfViewer(QFrame):
    """内嵌 PDF 阅读器——使用 PyMuPDF 渲染每一页为高清位图。

    支持：鼠标滚轮翻页、Ctrl+滚轮缩放、点击聚焦后键盘翻页。
    """

    ZOOM_MIN: float = 0.5
    ZOOM_MAX: float = 4.0
    ZOOM_STEP: float = 0.2

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("PdfViewer")
        self.setFocusPolicy(Qt.StrongFocus)

        self._doc: fitz.Document | None = None
        self._page_labels: list[QLabel] = []
        self._zoom: float = 1.0
        self._pending_render: bool = False

        # ── 外框 ──
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── 滚动区域 ──
        self._scroll = QScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setStyleSheet("QScrollArea { background: #FFFFFF; border: none; }")
        self._scroll.setAlignment(Qt.AlignHCenter)

        self._canvas = QWidget()
        self._canvas.setStyleSheet("background: #FFFFFF;")
        self._canvas_layout = QVBoxLayout(self._canvas)
        self._canvas_layout.setContentsMargins(16, 12, 16, 12)
        self._canvas_layout.setSpacing(6)
        self._canvas_layout.addStretch()

        self._scroll.setWidget(self._canvas)
        outer.addWidget(self._scroll)

    # ═══════════════════════════════════════════════════════════
    #  公开 API
    # ═══════════════════════════════════════════════════════════

    def load_pdf(self, path: str | Path) -> None:
        """加载并渲染 PDF 文件。"""
        self._clear()
        p = Path(path).resolve()

        if not p.exists():
            self._show_placeholder(f"📄 文件未找到：{p.name}")
            return

        try:
            self._doc = fitz.open(str(p))
        except Exception as exc:
            self._show_placeholder(f"⚠️ 无法打开 PDF：{exc}")
            return

        if self._doc.page_count == 0:
            self._show_placeholder("📄 PDF 文件为空")
            return

        self._render_all()

    # ═══════════════════════════════════════════════════════════
    #  渲染
    # ═══════════════════════════════════════════════════════════

    def _clear(self) -> None:
        """清空所有已渲染的页面。"""
        # 移除所有 page label（stretch 留在最后）
        while self._canvas_layout.count() > 1:
            item = self._canvas_layout.takeAt(0)
            if w := item.widget():
                w.setParent(None)
                w.deleteLater()
        self._page_labels.clear()
        self._doc = None

    def _show_placeholder(self, text: str) -> None:
        lbl = QLabel(text)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("color: #999; font-size: 16px; padding: 60px;")
        self._canvas_layout.insertWidget(0, lbl)

    def _render_all(self) -> None:
        """渲染所有页面。"""
        if self._doc is None:
            return

        self._clear_pages_only()
        view_w = self._viewport_width()

        for i in range(self._doc.page_count):
            page = self._doc[i]
            pix = self._render_page(page, view_w)
            lbl = QLabel()
            lbl.setPixmap(pix)
            lbl.setAlignment(Qt.AlignHCenter)
            lbl.setStyleSheet("background: #FFFFFF;")
            # 在 stretch 之前插入
            self._canvas_layout.insertWidget(self._canvas_layout.count() - 1, lbl)
            self._page_labels.append(lbl)

    def _clear_pages_only(self) -> None:
        """只清页面，不动 stretch。"""
        while self._canvas_layout.count() > 1:
            item = self._canvas_layout.takeAt(0)
            if w := item.widget():
                w.setParent(None)
                w.deleteLater()
        self._page_labels.clear()

    def _viewport_width(self) -> int:
        w = self._scroll.viewport().width() - 40
        return w if w >= 200 else 700

    def _render_page(self, page: fitz.Page, view_width: int) -> QPixmap:
        """将一页 PDF 渲染为 QPixmap，宽度适配视口。"""
        rect = page.rect
        scale = (view_width * self._zoom) / rect.width
        mat = fitz.Matrix(scale, scale)
        pix = page.get_pixmap(matrix=mat)

        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
        return QPixmap.fromImage(img)

    # ═══════════════════════════════════════════════════════════
    #  自适应：窗口大小变化时重新渲染
    # ═══════════════════════════════════════════════════════════

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._doc is None:
            return
        # 防抖：只在尺寸稳定后重渲染
        if self._pending_render:
            return
        self._pending_render = True
        QTimer.singleShot(200, self._resize_render)

    def _resize_render(self) -> None:
        self._pending_render = False
        if self._doc is None:
            return
        self._render_all()

    # ═══════════════════════════════════════════════════════════
    #  交互：缩放 & 键盘翻页
    # ═══════════════════════════════════════════════════════════

    def wheelEvent(self, event) -> None:
        if event.modifiers() & Qt.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self._zoom = min(self.ZOOM_MAX, self._zoom + self.ZOOM_STEP)
            else:
                self._zoom = max(self.ZOOM_MIN, self._zoom - self.ZOOM_STEP)
            self._render_all()
        else:
            super().wheelEvent(event)

    def keyPressEvent(self, event) -> None:
        sb = self._scroll.verticalScrollBar()
        if event.key() == Qt.Key_PageDown or event.key() == Qt.Key_J:
            sb.setValue(sb.value() + sb.pageStep())
        elif event.key() == Qt.Key_PageUp or event.key() == Qt.Key_K:
            sb.setValue(sb.value() - sb.pageStep())
        elif event.key() == Qt.Key_Home:
            sb.setValue(0)
        elif event.key() == Qt.Key_End:
            sb.setValue(sb.maximum())
        else:
            super().keyPressEvent(event)
