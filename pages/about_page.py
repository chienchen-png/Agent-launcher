from __future__ import annotations

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget


class AboutPage(QWidget):
    """关于软件 — 静态信息展示页。"""

    def __init__(self, animation_factor: float) -> None:
        super().__init__()
        _ = animation_factor  # 保持一致接口，暂未使用

        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(14)

        # ── header ───────────────────────────────────────────────
        title = QLabel("关于软件")
        title.setObjectName("PageTitle")
        intro = QLabel("智能体部署工作台 · Agent Launcher v1.0.0")
        intro.setObjectName("PageIntro")
        intro.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(intro)

        # ── scrollable content ───────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { background: #F7F8FA; width: 7px; border-radius: 3px; margin: 2px; }"
            "QScrollBar::handle:vertical { background: #C0C0C0; border-radius: 3px; min-height: 28px; }"
            "QScrollBar::handle:vertical:hover { background: #A0A0A0; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        sc = QVBoxLayout(scroll_content)
        sc.setContentsMargins(0, 0, 0, 0)
        sc.setSpacing(12)

        # ── 卡片：软件简介 ───────────────────────────────────────
        sc.addWidget(self._card(
            "软件简介",
            "本工具为财务智能体（Finance Recon Agent）提供一键式部署环境，"
            "自动完成 VS Code 安装、Python 环境配置、AI API 接入及工作区初始化，"
            "让财务人员无需技术背景即可快速上手 AI 辅助工作。",
        ))

        # ── 卡片：核心能力 ───────────────────────────────────────
        sc.addWidget(self._card(
            "核心能力",
            "✓  多智能体发现与管理\n"
            "✓  一键环境检测与组件安装\n"
            "✓  AI 模型 API 连通性验证\n"
            "✓  自动化 VS Code 工作区部署\n"
            "✓  Agent 知识库（规则 / 模板 / 别名）自动同步",
        ))

        # ── 卡片：使用流程 ───────────────────────────────────────
        sc.addWidget(self._card(
            "使用流程",
            "①  选择 Agent →  ②  环境检测与配置 →  ③  部署执行",
        ))

        # ── 卡片：技术栈 ─────────────────────────────────────────
        sc.addWidget(self._card(
            "技术栈",
            "PySide6  ·  Python 3.14  ·  PyMuPDF  ·  JSON\n"
            "VS Code CLI  ·  OpenAI 兼容 API",
        ))

        # ── 卡片：问题反馈 ───────────────────────────────────────
        sc.addWidget(self._card(
            "问题反馈",
            "如在使用过程中遇到任何问题或有改进建议，欢迎联系开发者：\n\n"
            "📞  电话：15049255781\n"
            "📧  邮箱：42416011@swufe.edu.cn",
        ))

        sc.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

    # ── 卡片构建器 ───────────────────────────────────────────────
    @staticmethod
    def _card(heading: str, body: str) -> QFrame:
        card = QFrame()
        card.setObjectName("ConfigCard")

        row = QHBoxLayout(card)
        row.setContentsMargins(18, 16, 18, 16)
        row.setSpacing(0)

        text_col = QVBoxLayout()
        text_col.setSpacing(6)
        name = QLabel(heading)
        name.setStyleSheet("font-size: 15px; font-weight: 700; color: #1F1F1F;")
        desc = QLabel(body)
        desc.setStyleSheet("font-size: 13px; color: #595959; line-height: 1.7;")
        desc.setWordWrap(True)
        text_col.addWidget(name)
        text_col.addWidget(desc)

        row.addLayout(text_col, 1)

        return card
