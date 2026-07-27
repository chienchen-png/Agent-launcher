from __future__ import annotations

import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from .paths import AGENT_SOURCE_DIR, LOG_DIR
from .vscode_manager import (
    write_finance_settings,
    write_chat_language_models,
    make_model_identifier,
)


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
        if not AGENT_SOURCE_DIR.exists():
            raise RuntimeError(f"未找到 Agent 文件夹: {AGENT_SOURCE_DIR}")
        if not self.target_folder.exists():
            self.target_folder.mkdir(parents=True, exist_ok=True)

        # 在目标文件夹下创建一个以 Agent 名称命名的子文件夹
        # 例如用户在桌面选择 C:\Users\xxx\Desktop → C:\Users\xxx\Desktop\Finance Recon Agent
        self.agent_folder = self.target_folder / AGENT_SOURCE_DIR.name

        # ── step 1: 复制 Agent 文件 ──
        self.step_changed.emit(1)
        self._append(f"[1/3] 正在复制智能体文件夹到: {self.agent_folder}")
        file_count = self._copy_template()
        if self._cancel_flag:
            raise RuntimeError("cancelled")
        self.progress.emit(33)
        self._append(f"文件复制完成，共 {file_count} 个文件。")

        # ── step 2: 写入 VS Code 配置 ──
        self.step_changed.emit(2)
        self._append("[2/3] 正在写入 VS Code 配置...")
        # 2a. 写入 BYOK 模型配置（chatLanguageModels.json）
        #     部署两个模型：主模型（deepseek-v4-pro）+ 快速模型（deepseek-v4-flash）
        provider_name = "FinanceReconAgent"
        model_identifier = write_chat_language_models(
            provider_name=provider_name,
            base_url=self.base_url,
            api_key=self.api_key,
            model_id=self.model,
        )

        # 部署第二个模型 deepseek-v4-flash（合并逻辑会保留已有的 deepseek-v4-pro）
        flash_model_id = "deepseek-v4-flash"
        write_chat_language_models(
            provider_name=provider_name,
            base_url=self.base_url,
            api_key=self.api_key,
            model_id=flash_model_id,
            tool_calling=True,
            vision=False,
            max_input_tokens=128000,
            max_output_tokens=16000,
        )
        self._append(f"已写入 BYOK 模型配置: {model_identifier} + {flash_model_id}")
        # 2b. 全局用户级 settings.json（locale、utilityModel 等）
        backup = write_finance_settings(
            self.base_url,
            self.api_key,
            self.model,
            model_identifier=model_identifier,
        )
        if self._cancel_flag:
            raise RuntimeError("cancelled")
        if backup:
            self._append(f"已备份原 settings.json: {backup}")
        # 2b. 工作区级配置（Agent 文件夹内的 .vscode/settings.json）
        self._write_workspace_settings()
        if self._cancel_flag:
            raise RuntimeError("cancelled")
        self.progress.emit(66)
        self._append("VS Code 配置写入完成。")

        # ── step 3: 启动 VS Code ──
        self.step_changed.emit(3)
        self._append("[3/3] 正在启动 VS Code...")
        code_cmd = self._find_code()
        if code_cmd is None:
            self._append("⚠ 未在系统中找到 code 命令。")
            self._append("  请确保 VS Code 已安装，或手动打开 Agent 文件夹。")
            self._append(f"  Agent 文件夹: {self.agent_folder}")
            self.progress.emit(100)
            return
        command = [code_cmd, str(self.agent_folder)]
        self._append("执行命令: " + " ".join(command))
        try:
            subprocess.Popen(command, creationflags=0x08000000)  # CREATE_NO_WINDOW
        except FileNotFoundError:
            self._append(f"⚠ 无法启动 VS Code ({code_cmd})，请手动打开 Agent 文件夹。")
            self._append(f"  Agent 文件夹: {self.agent_folder}")
            self.progress.emit(100)
            return
        # 等待 VS Code 启动完成，然后安装扩展
        time.sleep(3)
        self._append("正在安装 VS Code 扩展...")
        self._install_extensions(code_cmd)
        if self._cancel_flag:
            raise RuntimeError("cancelled")
        self.progress.emit(100)
        self._append("VS Code 已启动。")

    # 部署时自动安装的 VS Code 扩展列表
    _AUTO_EXTENSIONS = {
        "ms-ceintl.vscode-language-pack-zh-hans": "中文语言包",
        "denizhandaklr.copilot-vscode-deepseek": "DeepSeek for Copilot",
        "hediet.vscode-drawio": "Draw.io 流程图",
        "cweijan.vscode-office": "Office Viewer（Excel/Word 预览）",
    }

    def _install_extensions(self, code_cmd: str) -> None:
        """自动安装预配置的 VS Code 扩展。"""
        for ext_id, ext_name in self._AUTO_EXTENSIONS.items():
            if self._cancel_flag:
                return
            self._append(f"  正在安装 {ext_name} ({ext_id})...")
            try:
                result = subprocess.run(
                    [code_cmd, "--install-extension", ext_id, "--force"],
                    capture_output=True, text=True, timeout=120,
                    creationflags=0x08000000,
                )
                if result.returncode == 0:
                    self._append(f"  ✓ {ext_name} 安装成功")
                else:
                    self._append(f"  ⚠ {ext_name} 安装失败（退出码 {result.returncode}）")
                    if result.stderr:
                        self._append(f"    详情: {result.stderr.strip()[-200:]}")
            except Exception as exc:
                self._append(f"  ⚠ {ext_name} 安装异常: {exc}")

    @staticmethod
    def _find_code() -> str | None:
        """查找 code 命令（PATH → 常见安装目录）。"""
        import os as _os
        candidates: list[str] = []
        c = shutil.which("code")
        if c:
            candidates.append(c)
        for base in [
            _os.environ.get("LOCALAPPDATA", ""),
            _os.environ.get("ProgramFiles", ""),
        ]:
            if base:
                p = Path(base) / "Microsoft VS Code" / "bin" / "code.cmd"
                if p.exists():
                    candidates.append(str(p))
        for cand in candidates:
            try:
                r = subprocess.run([cand, "--version"], capture_output=True, timeout=5)
                if r.returncode == 0:
                    return cand
            except Exception:
                continue
        return None

    def _copy_template(self) -> int:
        """复制 AGENT_SOURCE_DIR 的全部内容到 agent_folder。返回复制的文件数。"""
        if self.agent_folder.exists():
            shutil.rmtree(self.agent_folder)
        self.agent_folder.mkdir(parents=True, exist_ok=True)

        file_count = 0
        for source in AGENT_SOURCE_DIR.rglob("*"):
            relative = source.relative_to(AGENT_SOURCE_DIR)
            destination = self.agent_folder / relative
            if source.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
                self.written_paths.append(destination)
                file_count += 1
        return file_count

    def _write_workspace_settings(self) -> None:
        """在 agent_folder 内创建 .vscode/settings.json，配置工作区级 VS Code 设置。"""
        import json as _json
        vscode_dir = self.agent_folder / ".vscode"
        vscode_dir.mkdir(parents=True, exist_ok=True)
        settings_path = vscode_dir / "settings.json"

        model_identifier = make_model_identifier("FinanceReconAgent", self.model)

        # 注：extensions.autoCheckUpdates / extensions.autoUpdate 只能写在用户设置，
        # 已由 write_finance_settings() 写入全局 settings.json，此处不重复。
        workspace_settings: dict = {
            "workbench.startupEditor": "none",
            "github.copilot.enable": {
                "*": True,
            },
            "github.copilot.chat.localeOverride": "zh-cn",
            # 匿名访问模式：完全绕过 Copilot 登录
            "chat.allowAnonymousAccess": True,
            # 工具模型使用 BYOK 模型（title 生成、commit message 等）
            "chat.utilityModel": model_identifier,
            "chat.utilitySmallModel": model_identifier,
        }

        # finance-agent 内部配置（供 Agent 工具脚本读取）
        # API key 在此仅用于 Agent 内部工具调用，不影响 VS Code Copilot 配置
        if self.base_url and self.api_key:
            workspace_settings["finance-agent"] = {
                "api_base_url": self.base_url,
                "api_key": self.api_key,
                "model": self.model,
                "model_identifier": model_identifier,
            }
            self._append("已写入 API 配置到工作区设置。")

        settings_path.write_text(
            _json.dumps(workspace_settings, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )
        self.written_paths.append(settings_path)
        self._append(f"已创建工作区配置: {settings_path}")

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
