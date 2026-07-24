from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool, Signal, QTimer
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from core.config_manager import ConfigManager
from core.env_checker import EnvChecker, validate_target_folder
from core.tasks import ApiTestTask, EnvCheckTask, InstallTask
from widgets.animated_button import AnimatedButton
from widgets.loading_bar import LoadingBar
from widgets.status_indicator import StatusIndicator


# ══════════════════════════════════════════════════════════════════
#  tiny horizontal dotted "connecting" animation row
# ══════════════════════════════════════════════════════════════════

class _ConfigCard(QFrame):
    """A single config card: left icon + title + status, right action button."""

    def __init__(self, key: str, icon: str, title: str, status_text: str, hint_text: str,
                 button_text: str, animation_factor: float, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ConfigCard")
        self.key = key
        self.animation_factor = animation_factor

        row = QHBoxLayout(self)
        row.setContentsMargins(18, 16, 18, 16)
        row.setSpacing(14)

        # icon
        icon_lbl = QLabel(icon)
        icon_lbl.setFixedSize(44, 44)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet("background: #F0F5FF; border-radius: 10px; font-size: 22px;")

        # text column
        text_col = QVBoxLayout()
        text_col.setSpacing(4)
        name = QLabel(title)
        name.setStyleSheet("font-size: 15px; font-weight: 700; color: #1F1F1F;")
        hint = QLabel(hint_text)
        hint.setStyleSheet("font-size: 12px; color: #8C8C8C;")
        hint.setWordWrap(True)
        hint.setObjectName(f"Hint_{key}")
        self.hint = hint
        text_col.addWidget(name)
        text_col.addWidget(hint)

        # status
        self.indicator = StatusIndicator(status_text, "warning", animation_factor)

        # action button
        self.action_btn = AnimatedButton(button_text, "secondary", False, animation_factor)
        self.action_btn.setFixedWidth(110)

        row.addWidget(icon_lbl)
        row.addLayout(text_col, 1)
        row.addWidget(self.indicator)
        row.addWidget(self.action_btn)

        # 垂直居中所有子元素
        row.setAlignment(icon_lbl, Qt.AlignVCenter)
        row.setAlignment(self.indicator, Qt.AlignVCenter)
        row.setAlignment(self.action_btn, Qt.AlignVCenter)

    def set_status(self, state: str, text: str) -> None:
        self.indicator.set_state(state, text)


# ══════════════════════════════════════════════════════════════════
#  ConfigSetupPage  (merged: env check + setup)
# ══════════════════════════════════════════════════════════════════

class ConfigSetupPage(QWidget):
    """环境检测 与 安装配置 合二为一。"""

    next_requested = Signal()

    def __init__(self, config: ConfigManager, animation_factor: float, shine_enabled: bool) -> None:
        super().__init__()
        self.config = config
        self.thread_pool = QThreadPool.globalInstance()
        self.current_task: EnvCheckTask | InstallTask | None = None
        self.animation_factor = animation_factor
        self.shine_enabled = shine_enabled
        self._check_started = False
        self._all_ok = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(14)

        # ── header ───────────────────────────────────────────────
        title = QLabel("环境与配置")
        title.setObjectName("PageTitle")
        intro = QLabel("检测部署环境，一键补齐缺失组件。未通过项可点击右侧按钮进行配置。")
        intro.setObjectName("PageIntro")
        intro.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(intro)

        # ── loading bar ──────────────────────────────────────────
        self.loading_bar = LoadingBar(animation_factor)
        layout.addWidget(self.loading_bar)

        # ── scrollable content area ──────────────────────────────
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

        # ── card 1: VS Code ──────────────────────────────────────
        self.vscode_card = _ConfigCard(
            "vscode", "💻", "VS Code", "待检测",
            "检测通过即可使用", "安装 VS Code", animation_factor, self,
        )
        self.vscode_card.action_btn.clicked.connect(lambda: self._install("vscode"))
        sc.addWidget(self.vscode_card)

        # ── card 2: Python ───────────────────────────────────────
        self.python_card = _ConfigCard(
            "python", "🐍", "Python 环境", "待检测",
            "检测通过即可使用", "安装 Python", animation_factor, self,
        )
        self.python_card.action_btn.clicked.connect(lambda: self._install("python"))
        sc.addWidget(self.python_card)

        # ── card 3: AI 模型 API ──────────────────────────────────
        api = self.config.api
        self.api_card = _ConfigCard(
            "api", "🔑", "AI 模型 API", "待检测",
            "填写 API 地址和密钥后方可使用", "填写配置", animation_factor, self,
        )
        self.api_card.action_btn.clicked.connect(self._toggle_api_form)
        sc.addWidget(self.api_card)

        # API 输入区（默认隐藏）
        self.api_form = QFrame()
        self.api_form.setObjectName("ApiForm")
        self.api_form.setVisible(False)
        self.api_form.setMinimumHeight(0)
        af = QVBoxLayout(self.api_form)
        af.setContentsMargins(18, 8, 18, 14)
        af.setSpacing(8)

        self.base_url_input = QLineEdit(api.get("base_url", ""))
        self.base_url_input.setPlaceholderText("https://api.deepseek.com")
        self.api_key_input = QLineEdit(api.get("api_key", ""))
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setPlaceholderText("sk-xxxxxxxxxxxxxxxx")
        self.model_input = QLineEdit(api.get("model", "deepseek-v4-pro"))
        self.model_input.setPlaceholderText("deepseek-v4-pro")

        for lbl, inp in [("Base URL", self.base_url_input), ("API Key", self.api_key_input), ("模型名称", self.model_input)]:
            row = QHBoxLayout()
            row.setSpacing(10)
            label = QLabel(lbl)
            label.setFixedWidth(70)
            label.setStyleSheet("font-size: 13px; color: #595959;")
            inp.setMinimumHeight(32)
            inp.setStyleSheet(
                "QLineEdit { border: 1px solid #D9D9D9; border-radius: 6px; padding: 0 10px;"
                " font-size: 13px; color: #262626; background: #FFF; }"
                "QLineEdit:focus { border-color: #1677FF; }"
            )
            row.addWidget(label)
            row.addWidget(inp, 1)
            af.addLayout(row)

        api_save = AnimatedButton("保存 API 配置", "primary", shine_enabled, animation_factor)
        api_save.setFixedWidth(120)
        api_save.clicked.connect(self._save_api)

        self.api_test_btn = AnimatedButton("测试连接", "secondary", False, animation_factor)
        self.api_test_btn.setFixedWidth(100)
        self.api_test_btn.clicked.connect(self._test_api_connection)

        af_actions = QHBoxLayout()
        af_actions.addStretch()
        af_actions.addWidget(self.api_test_btn)
        af_actions.addSpacing(8)
        af_actions.addWidget(api_save)
        af.addLayout(af_actions)
        sc.addWidget(self.api_form)

        # ── card 4: 目标文件夹 ───────────────────────────────────
        self.target_card = _ConfigCard(
            "target", "📁", "目标文件夹", "待检测",
            "选择 Agent 部署到的目标目录", "选择文件夹", animation_factor, self,
        )
        self.target_card.action_btn.clicked.connect(self._browse_target)
        sc.addWidget(self.target_card)

        # 文件夹输入区（默认隐藏）
        self.target_form = QFrame()
        self.target_form.setObjectName("TargetForm")
        self.target_form.setVisible(False)
        self.target_form.setMinimumHeight(0)
        tf = QHBoxLayout(self.target_form)
        tf.setContentsMargins(18, 8, 18, 14)
        tf.setSpacing(10)
        tf_label = QLabel("路径")
        tf_label.setFixedWidth(70)
        tf_label.setStyleSheet("font-size: 13px; color: #595959;")
        self.target_input = QLineEdit(self.config.target_folder)
        self.target_input.setPlaceholderText("选择文件夹路径…")
        self.target_input.setMinimumHeight(32)
        self.target_input.setStyleSheet(
            "QLineEdit { border: 1px solid #D9D9D9; border-radius: 6px; padding: 0 10px;"
            " font-size: 13px; color: #262626; background: #FFF; }"
            "QLineEdit:focus { border-color: #1677FF; }"
        )
        browse = AnimatedButton("浏览…", "secondary", False, animation_factor)
        browse.clicked.connect(self._browse_target)
        tf.addWidget(tf_label)
        tf.addWidget(self.target_input, 1)
        tf.addWidget(browse)
        sc.addWidget(self.target_form)

        sc.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

        # ── bottom actions ───────────────────────────────────────
        actions = QHBoxLayout()
        self.refresh_btn = AnimatedButton("重新检测", "secondary", False, animation_factor)
        self.continue_btn = AnimatedButton("继续部署", "primary", shine_enabled, animation_factor)
        self.refresh_btn.clicked.connect(self.run_check)
        self.continue_btn.clicked.connect(self._go_next)
        self.continue_btn.setEnabled(False)
        actions.addWidget(self.refresh_btn)
        actions.addStretch()
        actions.addWidget(self.continue_btn)
        layout.addLayout(actions)

        # auto-run check on first show
        QTimer.singleShot(100, self.run_check)

    # ══════════════════════════════════════════════════════════════
    #  check
    # ══════════════════════════════════════════════════════════════

    def run_check(self) -> None:
        self.vscode_card.set_status("warning", "检测中")
        self.python_card.set_status("warning", "检测中")
        self.api_card.set_status("warning", "检测中")
        self.target_card.set_status("warning", "检测中")
        self.continue_btn.setEnabled(False)
        self.loading_bar.start(min_duration_ms=1200)
        self._check_started = True
        task = EnvCheckTask(EnvChecker(self.config))
        task.signals.results.connect(self._apply_results)
        task.signals.error.connect(self._show_error)
        task.signals.done.connect(self._clear_task)
        self.current_task = task
        self.thread_pool.start(task)

    def _apply_results(self, results: list) -> None:
        cards = {
            "vscode": self.vscode_card,
            "python": self.python_card,
            "api": self.api_card,
            "target": self.target_card,
        }
        self._all_ok = True
        for r in results:
            card = cards.get(r.key)
            if card is None:
                continue
            state = "success" if r.ok else "error"
            card.set_status(state, r.message)
            if r.key == "vscode":
                card.hint.setText("已安装" if r.ok else "未检测到，请点击右侧安装")
            elif r.key == "python":
                card.hint.setText(r.message if r.ok else "未检测到，请点击右侧安装")
            elif r.key == "api":
                card.hint.setText("已配置" if r.ok else "未配置，点击右侧填写 API 信息")
                # auto-expand form if not configured
                if not r.ok:
                    self.api_form.setVisible(True)
            elif r.key == "target":
                card.hint.setText(r.message if r.ok else "未选择，请点击右侧浏览")
                if not r.ok:
                    self.target_form.setVisible(True)
            if not r.ok:
                self._all_ok = False
        self.continue_btn.setEnabled(self._all_ok)
        if self._check_started:
            self.loading_bar.finish()
            self._check_started = False

    def _show_error(self, message: str) -> None:
        for card in [self.vscode_card, self.python_card, self.api_card, self.target_card]:
            card.set_status("error", message)
        if self._check_started:
            self.loading_bar.finish()
            self._check_started = False

    def _clear_task(self) -> None:
        self.current_task = None

    # ══════════════════════════════════════════════════════════════
    #  install
    # ══════════════════════════════════════════════════════════════

    def _install(self, kind: str) -> None:
        task = InstallTask(kind)
        task.signals.results.connect(lambda _: QMessageBox.information(self, "安装完成", "安装命令已执行完成。"))
        task.signals.error.connect(lambda msg: QMessageBox.warning(self, "安装失败", msg))
        task.signals.done.connect(self._clear_task)
        self.current_task = task
        self.thread_pool.start(task)

    # ══════════════════════════════════════════════════════════════
    #  API form
    # ══════════════════════════════════════════════════════════════

    def _toggle_api_form(self) -> None:
        self.api_form.setVisible(not self.api_form.isVisible())

    def _save_api(self) -> None:
        base_url = self.base_url_input.text().strip()
        api_key = self.api_key_input.text().strip()
        model = self.model_input.text().strip() or "deepseek-v4-pro"
        if not base_url or not api_key:
            QMessageBox.warning(self, "配置不完整", "请填写 Base URL 和 API Key。")
            return
        self.config.update_api(base_url, api_key, model)
        self.config.api["verified"] = False  # 保存后重置验证状态
        self.config.save()
        # API 已填写但未测试 → 提示测试
        self.api_card.set_status("warning", "⚠ 待测试")
        self.api_card.hint.setText('已填写，请点击下方"测试连接"验证连通性')
        # 保持表单展开，让用户能看到测试按钮
        self.api_form.setVisible(True)

    # ══════════════════════════════════════════════════════════════
    #  API 连通性测试
    # ══════════════════════════════════════════════════════════════

    def _test_api_connection(self) -> None:
        """向当前填写的 API 地址发送一条最简消息以验证连通性。"""
        base_url = self.base_url_input.text().strip()
        api_key = self.api_key_input.text().strip()
        model = self.model_input.text().strip() or "deepseek-v4-pro"

        if not base_url:
            QMessageBox.warning(self, "缺少 Base URL", "请先填写 API 地址。")
            return
        if not api_key:
            QMessageBox.warning(self, "缺少 API Key", "请先填写 API Key。")
            return

        # UI 反馈：按钮变为加载态
        self.api_test_btn.setEnabled(False)
        self.api_test_btn.setText("测试中…")
        self.api_card.set_status("warning", "测试连接中…")

        task = ApiTestTask(base_url, api_key, model)
        task.signals.success.connect(self._on_api_test_ok)
        task.signals.failure.connect(self._on_api_test_fail)
        task.signals.done.connect(self._on_api_test_done)
        self.thread_pool.start(task)

    def _on_api_test_ok(self, message: str) -> None:
        self.api_card.set_status("success", "已配置")
        self.api_card.hint.setText(message)
        self.api_form.setVisible(False)
        self.config.mark_api_verified()
        QMessageBox.information(self, "连接成功", message)
        # 重新检测以更新继续部署按钮状态
        self.run_check()

    def _on_api_test_fail(self, error: str) -> None:
        self.api_card.set_status("error", "连接失败")
        self.api_card.hint.setText(f"❌ {error}")
        QMessageBox.warning(self, "连接失败", error)

    def _on_api_test_done(self) -> None:
        self.api_test_btn.setEnabled(True)
        self.api_test_btn.setText("测试连接")

    # ══════════════════════════════════════════════════════════════
    #  target folder
    # ══════════════════════════════════════════════════════════════

    def _browse_target(self) -> None:
        current = self.target_input.text().strip() or str(Path.home())
        selected = QFileDialog.getExistingDirectory(self, "选择部署目标文件夹", current)
        if selected:
            self.target_input.setText(selected)
            self.config.target_folder = selected
            self.config.save()
            self.target_card.set_status("success", selected)
            self.target_card.hint.setText(selected)
            self.run_check()

    # ══════════════════════════════════════════════════════════════
    #  continue
    # ══════════════════════════════════════════════════════════════

    def _go_next(self) -> None:
        # final save API settings
        base_url = self.base_url_input.text().strip()
        api_key = self.api_key_input.text().strip()
        model = self.model_input.text().strip() or "deepseek-v4-pro"
        if base_url and api_key:
            self.config.update_api(base_url, api_key, model)
        target = self.target_input.text().strip()
        if target:
            ok, msg = validate_target_folder(target)
            if not ok:
                QMessageBox.warning(self, "目标文件夹无效", msg)
                return
            self.config.target_folder = target
        self.config.save()
        self.next_requested.emit()
