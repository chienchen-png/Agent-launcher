from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal, Qt, QPropertyAnimation, QEasingCurve, QPoint, QTimer
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from core.agent_discovery import AgentInfo, discover_agents
from widgets.animated_button import AnimatedButton
from widgets.animated_card import AnimatedCard
from widgets.loading_bar import LoadingBar
from widgets.pdf_viewer import PdfViewer


# ══════════════════════════════════════════════════════════════════
#  WelcomePage  (manual 2-page container, slide animation)
# ══════════════════════════════════════════════════════════════════

class WelcomePage(QWidget):
    next_requested = Signal()

    def __init__(self, animation_factor: float, shine_enabled: bool) -> None:
        super().__init__()
        self._selected: AgentInfo | None = None
        self._cards: list[AnimatedCard] = []
        self._current_page = 0        # 0 = list,  1 = readme
        self._animating = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 36, 40, 30)
        outer.setSpacing(18)

        heading = QLabel("选择 Agent")
        heading.setStyleSheet("font-size: 26px; font-weight: 700; color: #1F1F1F;")
        outer.addWidget(heading)

        # ── loading bar（PDF 加载时显示）──
        self.loading_bar = LoadingBar(animation_factor)
        outer.addWidget(self.loading_bar)

        # ── page container (plain QWidget, not QStackedWidget) ──
        self._pages = QWidget()
        self._pages.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # ── PAGE 0: agent list ──────────────────────────────────
        self._page0 = QWidget(self._pages)
        p0 = QVBoxLayout(self._page0)
        p0.setContentsMargins(0, 0, 0, 0)
        p0.setSpacing(10)

        intro = QLabel("选择一个智能体开始部署。点击卡片选中，点击「查看介绍」阅读完整功能说明。")
        intro.setStyleSheet("font-size: 14px; color: #8C8C8C; line-height: 1.6;")
        intro.setWordWrap(True)
        p0.addWidget(intro)

        scroll = QScrollArea(self._page0)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.agent_list = QVBoxLayout()
        self.agent_list.setSpacing(12)
        self.agent_list.setContentsMargins(0, 0, 0, 0)
        self.agent_list.addStretch()
        list_c = QWidget()
        list_c.setStyleSheet("background: transparent;")
        list_c.setLayout(self.agent_list)
        scroll.setWidget(list_c)
        p0.addWidget(scroll, 1)
        self._page0.show()

        # ── PAGE 1: PDF 阅读器 ───────────────────────────────
        self._page1 = QWidget(self._pages)
        p1 = QVBoxLayout(self._page1)
        p1.setContentsMargins(0, 0, 0, 0)
        p1.setSpacing(10)

        hdr = QHBoxLayout()
        back_btn = AnimatedButton("← 返回列表", "secondary", False, animation_factor)
        back_btn.setFixedWidth(110)
        back_btn.clicked.connect(self._back_to_list)
        self.readme_title = QLabel()
        self.readme_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #1F1F1F;")
        hdr.addWidget(back_btn)
        hdr.addWidget(self.readme_title, 1)
        p1.addLayout(hdr)

        self.pdf_viewer = PdfViewer(self._page1)
        p1.addWidget(self.pdf_viewer, 1)
        self._page1.hide()

        outer.addWidget(self._pages, 1)

        # ── Bottom (shared) ─────────────────────────────────────
        acts = QHBoxLayout()
        acts.setContentsMargins(0, 6, 0, 0)
        acts.addStretch()
        self.next_btn = AnimatedButton("下一步：环境与配置", "primary", shine_enabled, animation_factor)
        self.next_btn.setEnabled(False)
        self.next_btn.setMinimumWidth(180)
        self.next_btn.clicked.connect(self.next_requested.emit)
        acts.addWidget(self.next_btn)
        outer.addLayout(acts)

        self._populate_agents()

    # ── resize: keep both pages at the container's size ─────────

    def resizeEvent(self, event: object) -> None:
        super().resizeEvent(event)
        s = self._pages.size()
        self._page0.resize(s)
        self._page1.resize(s)

    # ── slide transition ────────────────────────────────────────

    def _slide_to(self, target: int) -> None:
        if self._animating or self._current_page == target:
            return
        self._animating = True
        w = self._pages.width()
        # direction: 0→1 slides left from right (+1); 1→0 slides right from left (-1)
        direction = 1 if target == 1 else -1

        src = self._page0 if self._current_page == 0 else self._page1
        dst = self._page1 if target == 1 else self._page0

        # position dst off-screen
        dst.resize(w, self._pages.height())
        dst.move(direction * w, 0)
        dst.show()
        dst.raise_()
        src.raise_()
        src.move(0, 0)

        self._current_page = target

        anim_src = QPropertyAnimation(src, b"pos", self)
        anim_src.setDuration(300)
        anim_src.setStartValue(QPoint(0, 0))
        anim_src.setEndValue(QPoint(-direction * w, 0))
        anim_src.setEasingCurve(QEasingCurve.InOutCubic)

        anim_dst = QPropertyAnimation(dst, b"pos", self)
        anim_dst.setDuration(300)
        anim_dst.setStartValue(QPoint(direction * w, 0))
        anim_dst.setEndValue(QPoint(0, 0))
        anim_dst.setEasingCurve(QEasingCurve.InOutCubic)

        def on_finish() -> None:
            src.hide()
            self._animating = False

        anim_dst.finished.connect(on_finish)
        anim_src.start()
        anim_dst.start()

    def _back_to_list(self) -> None:
        self._slide_to(0)

    # ── agent cards ──────────────────────────────────────────────

    def _populate_agents(self) -> None:
        agents = discover_agents()
        if not agents:
            empty = QLabel("未发现可用的 Agent 模板。\n请将 Agent 文件夹放入 Templates/ 目录。")
            empty.setStyleSheet("color: #8C8C8C; font-size: 14px; padding: 40px;")
            empty.setAlignment(Qt.AlignCenter)
            self.agent_list.insertWidget(0, empty)
            return
        for agent in agents:
            card = self._agent_card(agent)
            self._cards.append(card)
            self.agent_list.insertWidget(self.agent_list.count() - 1, card)

    def _agent_card(self, agent: AgentInfo) -> AnimatedCard:
        card = AnimatedCard(1.0)
        card.setCursor(Qt.PointingHandCursor)
        card.setMinimumHeight(140)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        inner = QHBoxLayout(card)
        inner.setContentsMargins(20, 20, 24, 20)
        inner.setSpacing(20)

        icon = QLabel("🤖")
        icon.setFixedSize(56, 56)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("background: #F0F5FF; border-radius: 14px; font-size: 28px;")

        text_col = QVBoxLayout()
        text_col.setSpacing(6)

        name = QLabel(agent.name)
        name.setStyleSheet("font-size: 18px; font-weight: 700; color: #1F1F1F;")

        # 纯文本简介，不做 markdown 截断
        summary = agent.description or "支持智能财务填充与表格数据校验，以 AI 重构财务工作流"
        desc = QLabel(summary)
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 13px; color: #595959; line-height: 1.6;")

        text_col.addWidget(name)
        text_col.addWidget(desc)

        btn_col = QVBoxLayout()
        btn_col.setAlignment(Qt.AlignVCenter)
        rb = AnimatedButton("查看介绍", "secondary", False, 1.0)
        rb.setFixedWidth(100)
        rb.clicked.connect(lambda: self._show_readme(agent, card))
        btn_col.addWidget(rb)

        inner.addWidget(icon)
        inner.addLayout(text_col, 1)
        inner.addLayout(btn_col)

        card.mousePressEvent = lambda e, a=agent, c=card: self._select_agent(a, c)
        return card

    # ── selection ────────────────────────────────────────────────

    def _select_agent(self, agent: AgentInfo, card: AnimatedCard) -> None:
        self._selected = agent
        self.next_btn.setEnabled(True)
        for c in self._cards:
            c.selected = (c is card)

    def _show_readme(self, agent: AgentInfo, card: AnimatedCard) -> None:
        self._select_agent(agent, card)
        self.readme_title.setText(agent.name)

        # 先展示加载条，延迟加载 PDF（让 UI 有机会渲染进度条）
        self.loading_bar.start(min_duration_ms=800)
        QTimer.singleShot(60, lambda: self._load_pdf_deferred(agent))

    def _load_pdf_deferred(self, agent: AgentInfo) -> None:
        """后台加载 PDF → 进度条冲过终点 → 等动画播完再切入阅读页。"""
        pdf_path = Path(__file__).resolve().parent.parent / "assets" / "README.pdf"
        self.pdf_viewer.load_pdf(pdf_path)
        self.loading_bar.finish()
        # 等进度条 100% 动画 + 隐藏延迟全部结束后，再弹出 PDF 页面
        QTimer.singleShot(500, lambda: self._slide_to(1))
