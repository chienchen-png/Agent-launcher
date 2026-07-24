"""登录验证页面 —— 邀请码 + 使用须知确认。"""

from __future__ import annotations

from PySide6.QtCore import Qt, QPoint, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFrame, QGraphicsDropShadowEffect,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QWidget, QTextEdit,
)

INVITE_CODE = "11223344"

USAGE_TERMS = """<h2 style="color:#1F1F1F;margin-bottom:12px;">📋 使用须知</h2>

<h3 style="color:#1677FF;">一、AI 输出风险提示</h3>
<p>本软件集成了大语言模型（LLM）能力，AI 生成的内容可能存在不准确、不完整或误导性信息。所有 AI 输出结果仅供辅助参考，<b>不应作为财务决策的唯一依据</b>。用户必须对 AI 产出的数据核对结果进行独立复核。</p>

<h3 style="color:#1677FF;">二、数据安全声明</h3>
<p>请勿在软件中上传包含<b>个人隐私信息、商业机密、未脱敏财务数据</b>的文件。本软件为本地部署工具，不会主动上传用户数据至第三方服务器，但通过 API 调用大模型时，数据将传输至所选模型服务商。用户需自行评估数据传输风险并遵守所在组织的安全合规要求。</p>

<h3 style="color:#1677FF;">三、免责条款</h3>
<p>开发者（及软件提供方）对以下情况不承担任何责任：</p>
<ul>
<li>因 AI 输出错误导致的财务损失或商业决策失误</li>
<li>因 API 服务中断、网络故障导致的工作延误</li>
<li>因用户未进行人工复核直接使用 AI 结果引发的后果</li>
<li>因违反数据安全规定导致的信息泄露</li>
</ul>

<h3 style="color:#1677FF;">四、用户义务</h3>
<p>使用本软件即表示您确认：</p>
<ul>
<li>已充分了解 AI 技术的局限性</li>
<li>将对所有 AI 输出结果进行必要的人工核查</li>
<li>遵守所在机构的数据安全和信息管理规定</li>
<li>不将本软件用于任何违法或违规用途</li>
</ul>

<h3 style="color:#1677FF;">五、知识产权</h3>
<p>本软件及其生成的报告仅供内部使用，未经授权不得用于商业再分发或转售。</p>

<p style="color:#8C8C8C;margin-top:16px;">如有疑问，请联系：📞 15049255781　📧 42416011@swufe.edu.cn</p>
"""


class TermsDialog(QDialog):
    """使用须知弹窗。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("使用须知")
        self.setMinimumSize(560, 480)
        self.resize(600, 520)
        self.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint)
        self.setStyleSheet("""
            QDialog {
                background: #FFFFFF;
                border-radius: 12px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        scroll = QTextEdit()
        scroll.setReadOnly(True)
        scroll.setHtml(USAGE_TERMS)
        scroll.setStyleSheet("""
            QTextEdit {
                border: 1px solid #E8E8E8;
                border-radius: 10px;
                padding: 12px;
                font-size: 13px;
                color: #262626;
                background: #FAFAFA;
            }
        """)
        layout.addWidget(scroll)

        close_btn = QPushButton("我已了解，关闭")
        close_btn.setFixedWidth(140)
        close_btn.setStyleSheet("""
            QPushButton {
                background: #1677FF;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                min-height: 36px;
                font-size: 14px;
                font-weight: 600;
                padding: 0 16px;
            }
            QPushButton:hover {
                background: #4096FF;
            }
        """)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignRight)


class LoginPage(QDialog):
    """登录验证对话框。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(440, 420)
        self.setWindowTitle("Agent Launcher — 登录验证")
        self._setup_ui()

    # ── UI 构建 ────────────────────────────────────────────

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)

        container = QFrame()
        container.setObjectName("LoginContainer")
        container.setStyleSheet("""
            #LoginContainer {
                background: #FFFFFF;
                border: 1.5px solid #D9D9D9;
                border-radius: 12px;
            }
        """)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 30))
        container.setGraphicsEffect(shadow)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(14)

        # ── 标题区 ──
        icon_label = QLabel("🚀")
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet("font-size: 40px;")
        layout.addWidget(icon_label)

        title = QLabel("Agent Launcher")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color:#1F1F1F;font-size:22px;font-weight:700;")
        layout.addWidget(title)

        subtitle = QLabel("智能体部署工作台")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color:#8C8C8C;font-size:13px;")
        layout.addWidget(subtitle)

        layout.addSpacing(6)

        # ── 邀请码输入 ──
        code_label = QLabel("邀请码")
        code_label.setStyleSheet("color:#262626;font-weight:600;font-size:14px;")
        layout.addWidget(code_label)

        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("请输入邀请码")
        self.code_input.setEchoMode(QLineEdit.Password)
        self.code_input.setStyleSheet("""
            QLineEdit {
                min-height: 40px;
                font-size: 15px;
            }
        """)
        self.code_input.textChanged.connect(self._on_input_changed)
        layout.addWidget(self.code_input)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color:#FF4D4F;font-size:12px;")
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)

        # ── 使用须知 + 勾选框 ──
        terms_row = QHBoxLayout()
        terms_row.setSpacing(4)

        self.checkbox = QCheckBox("我已阅读并同意")
        self.checkbox.setStyleSheet("""
            QCheckBox { color: #595959; font-size: 13px; }
            QCheckBox::indicator {
                width: 18px; height: 18px;
                border: 2px solid #D9D9D9;
                border-radius: 4px;
                background: #FFFFFF;
            }
            QCheckBox::indicator:checked {
                background: #1677FF;
                border-color: #1677FF;
            }
        """)
        self.checkbox.stateChanged.connect(self._on_input_changed)
        terms_row.addWidget(self.checkbox)

        self.terms_link = QLabel('<a href="#" style="color:#1677FF;text-decoration:none;font-weight:600;">《使用须知》</a>')
        self.terms_link.setCursor(Qt.PointingHandCursor)
        self.terms_link.setStyleSheet("font-size:13px;")
        self.terms_link.linkActivated.connect(self._show_terms)
        terms_row.addWidget(self.terms_link)
        terms_row.addStretch()
        layout.addLayout(terms_row)

        layout.addSpacing(8)

        # ── 进入按钮 ──
        self.submit_btn = QPushButton("进入系统")
        self.submit_btn.setEnabled(False)
        self.submit_btn.setStyleSheet("""
            QPushButton {
                background: #1677FF;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                min-height: 42px;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton:hover {
                background: #4096FF;
            }
            QPushButton:disabled {
                background: #D9D9D9;
                color: #8C8C8C;
            }
        """)
        self.submit_btn.clicked.connect(self._try_login)
        layout.addWidget(self.submit_btn)

        outer.addWidget(container)

    # ── 逻辑 ──────────────────────────────────────────────

    def _on_input_changed(self) -> None:
        """密码和复选框任一变化时，更新按钮状态。"""
        has_code = len(self.code_input.text().strip()) > 0
        checked = self.checkbox.isChecked()
        self.submit_btn.setEnabled(has_code and checked)
        # 输入改变时清除错误状态
        if self.error_label.isVisible():
            self.error_label.setVisible(False)
            self.code_input.setStyleSheet("""
                QLineEdit { min-height: 40px; font-size: 15px; }
            """)

    def _show_terms(self, _link: str) -> None:
        TermsDialog(self).exec()

    def _try_login(self) -> None:
        code = self.code_input.text().strip()
        if code != INVITE_CODE:
            self._show_error("邀请码错误，请重新输入")
            return
        self.accept()

    def _show_error(self, message: str) -> None:
        """显示错误信息 + 红色边框 + 抖动动画。"""
        self.error_label.setText(message)
        self.error_label.setVisible(True)
        self.code_input.setStyleSheet("""
            QLineEdit {
                min-height: 40px; font-size: 15px;
                border: 1.5px solid #FF4D4F;
                background: #FFF2F0;
            }
        """)
        self._shake(self.code_input)

    # ── 抖动动画 ──────────────────────────────────────────

    def _shake(self, target: QWidget) -> None:
        original_x = target.x()
        anim = QPropertyAnimation(target, b"pos")
        anim.setDuration(400)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.setKeyValues([
            (0.00, target.pos()),
            (0.10, target.pos() + QPoint(6, 0)),
            (0.20, target.pos() + QPoint(-6, 0)),
            (0.30, target.pos() + QPoint(5, 0)),
            (0.40, target.pos() + QPoint(-5, 0)),
            (0.55, target.pos() + QPoint(3, 0)),
            (0.70, target.pos() + QPoint(-2, 0)),
            (0.85, target.pos() + QPoint(1, 0)),
            (1.00, target.pos()),
        ])
        anim.start(QPropertyAnimation.DeleteWhenStopped)
