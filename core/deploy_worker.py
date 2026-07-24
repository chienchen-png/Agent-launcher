from __future__ import annotations

import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from .paths import AGENT_TEMPLATE_DIR, LOG_DIR
from .vscode_manager import write_finance_settings


class DeployWorker(QThread):
    log = Signal(str)
    progress = Signal(int)
    step_changed = Signal(int)
    failed = Signal(str)
    finished_ok = Signal()
    cancelled = Signal()

    def __init__(self, target_folder: str, base_url: str, api_key: str, model: str) -> None:
        super().__init__()
        self.target_folder = Path(target_folder)
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self.written_paths: list[Path] = []
        self.log_lines: list[str] = []
        self._cancel_flag = False

    def cancel(self) -> None:
        self._cancel_flag = True

    def run(self) -> None:
        try:
            self._deploy()
            self._write_log()
            self.finished_ok.emit()
        except Exception as exc:
            if self._cancel_flag:
                msg = "用户取消了部署"
            else:
                msg = str(exc)
            self._append(f"部署失败: {msg}")
            self._rollback_written_files()
            self._write_log()
            if self._cancel_flag:
                self.cancelled.emit()
            else:
                self.failed.emit(msg)

    def _append(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{stamp}] {message}"
        self.log_lines.append(line)
        self.log.emit(line)

    def _deploy(self) -> None:
        if not AGENT_TEMPLATE_DIR.exists():
            raise RuntimeError(f"未找到 Agent 模板文件夹: {AGENT_TEMPLATE_DIR}")
        if not self.target_folder.exists():
            self.target_folder.mkdir(parents=True, exist_ok=True)

        self.step_changed.emit(1)
        self._append("[1/3] 正在复制智能体文件到目标文件夹...")
        self._copy_template()
        if self._cancel_flag:
            raise RuntimeError("cancelled")
        self.progress.emit(33)
        self._append("文件复制完成。")

        self.step_changed.emit(2)
        self._append("[2/3] 正在写入 VS Code 配置...")
        backup = write_finance_settings(self.base_url, self.api_key, self.model)
        if self._cancel_flag:
            raise RuntimeError("cancelled")
        self.progress.emit(66)
        if backup:
            self._append(f"已备份原 settings.json: {backup}")
        self._append("VS Code 配置写入完成。")

        self.step_changed.emit(3)
        self._append("[3/3] 正在启动 VS Code...")
        command = ["code", str(self.target_folder)]
        self._append("执行命令: " + " ".join(command))
        proc = subprocess.Popen(command)
        time.sleep(2)
        if self._cancel_flag:
            raise RuntimeError("cancelled")
        if proc.poll() is not None:
            raise RuntimeError("VS Code 未能保持启动，请手动打开目标文件夹。")
        self.progress.emit(100)
        self._append("VS Code 已启动。")

    def _copy_template(self) -> None:
        for source in AGENT_TEMPLATE_DIR.rglob("*"):
            relative = source.relative_to(AGENT_TEMPLATE_DIR)
            destination = self.target_folder / relative
            if source.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
                self.written_paths.append(destination)

    def _rollback_written_files(self) -> None:
        if not self.written_paths:
            return
        self._append("正在回滚本次复制的文件...")
        for path in reversed(self.written_paths):
            try:
                if path.exists():
                    path.unlink()
            except OSError as exc:
                self._append(f"回滚失败: {path} ({exc})")
        self._append("文件回滚处理完成。")

    def _write_log(self) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = LOG_DIR / f"deploy_{timestamp}.log"
        log_path.write_text("\n".join(self.log_lines), encoding="utf-8")
