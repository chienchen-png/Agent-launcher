from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit, QVBoxLayout, QWidget

from core.config_manager import ConfigManager
from core.deploy_worker import DeployWorker
from widgets.animated_button import AnimatedButton
from widgets.progress_widgets import AnimatedProgressBar
from widgets.status_indicator import StatusIndicator


class DeployPage(QWidget):
    back_requested = Signal()

    def __init__(self, config: ConfigManager, animation_factor: float, shine_enabled: bool) -> None:
        super().__init__()
        self.config = config
        self.worker: DeployWorker | None = None
        self.animation_factor = animation_factor
        self.shine_enabled = shine_enabled
        self.steps: list[StatusIndicator] = []
        self.step_titles = ["复制 Agent", "写入配置", "启动 VS Code"]

        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(16)
        title = QLabel("部署执行")
        title.setObjectName("PageTitle")
        intro = QLabel("执行文件复制、VS Code 配置写入和工作区启动。")
        intro.setObjectName("PageIntro")
        intro.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(intro)

        step_row = QFrame()
        step_row.setObjectName("CheckRow")
        step_layout = QHBoxLayout(step_row)
        step_layout.setContentsMargins(20, 14, 20, 14)
        for label in self.step_titles:
            indicator = StatusIndicator(label, "warning", animation_factor)
            self.steps.append(indicator)
            step_layout.addWidget(indicator)
        layout.addWidget(step_row)

        self.progress = AnimatedProgressBar(animation_factor)
        layout.addWidget(self.progress)
        self.log_output = QPlainTextEdit()
        self.log_output.setObjectName("LogConsole")
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumHeight(250)
        layout.addWidget(self.log_output)

        actions = QHBoxLayout()
        back_button = AnimatedButton("返回配置", "secondary", False, animation_factor)
        self.deploy_button = AnimatedButton("开始部署", "primary", shine_enabled, animation_factor)
        self.cancel_button = AnimatedButton("取消部署", "danger", False, animation_factor)
        self.cancel_button.hide()
        back_button.clicked.connect(self.back_requested.emit)
        self.deploy_button.clicked.connect(self.start_deploy)
        self.cancel_button.clicked.connect(self._cancel_deploy)
        actions.addWidget(back_button)
        actions.addStretch()
        actions.addWidget(self.cancel_button)
        actions.addWidget(self.deploy_button)
        layout.addLayout(actions)

    def start_deploy(self) -> None:
        api = self.config.api
        self.log_output.clear()
        self.progress.set_smooth_value(0)
        for title, step in zip(self.step_titles, self.steps, strict=True):
            step.set_state("warning", title)
        self.deploy_button.setEnabled(False)
        self.cancel_button.show()
        self.worker = DeployWorker(
            self.config.target_folder,
            api.get("base_url", ""),
            api.get("api_key", ""),
            api.get("model", "deepseek-v4-pro"),
        )
        self.worker.log.connect(self._append_log)
        self.worker.progress.connect(self.progress.set_smooth_value)
        self.worker.step_changed.connect(self._set_step)
        self.worker.failed.connect(self._failed)
        self.worker.finished_ok.connect(self._finished)
        self.worker.cancelled.connect(self._cancelled)
        self.worker.start()

    def _cancel_deploy(self) -> None:
        if self.worker and self.worker.isRunning():
            self.cancel_button.setEnabled(False)
            self._append_log("⚠ 正在取消部署，请稍候...")
            self.worker.cancel()

    def _cancelled(self) -> None:
        self._reset_ui()
        for title, indicator in zip(self.step_titles, self.steps, strict=True):
            indicator.set_state("warning", title)
        QMessageBox.information(self, "已取消", "部署已取消，所有文件已清理。")


    def _reset_ui(self) -> None:
        self.deploy_button.setEnabled(True)
        self.cancel_button.hide()
        self.cancel_button.setEnabled(True)

    def _append_log(self, line: str) -> None:
        self.log_output.appendPlainText(line)

    def _set_step(self, step: int) -> None:
        for index, indicator in enumerate(self.steps, start=1):
            if index < step:
                indicator.set_state("success", self.step_titles[index - 1])
            elif index == step:
                indicator.set_state("warning", "进行中")
            else:
                indicator.set_state("warning", self.step_titles[index - 1])

    def _failed(self, message: str) -> None:
        self._reset_ui()
        for title, indicator in zip(self.step_titles, self.steps, strict=True):
            if indicator.state == "warning":
                indicator.set_state("error", title)
                break
        QMessageBox.warning(self, "部署失败", message)

    def _finished(self) -> None:
        self._reset_ui()
        for title, indicator in zip(self.step_titles, self.steps, strict=True):
            indicator.set_state("success", title)
        QMessageBox.information(self, "部署完成", "Finance Recon Agent 已部署完成。")
