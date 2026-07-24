from __future__ import annotations

import os
import shutil
import subprocess
import winreg
from dataclasses import dataclass
from pathlib import Path

from .config_manager import ConfigManager


@dataclass
class CheckResult:
    key: str
    name: str
    ok: bool
    message: str


class EnvChecker:
    def __init__(self, config: ConfigManager) -> None:
        self.config = config

    def check_all(self) -> list[CheckResult]:
        return [
            self.check_vscode(),
            self.check_python(),
            self.check_api(),
            self.check_target_folder(),
        ]

    def check_vscode(self) -> CheckResult:
        code_cmd = shutil.which("code")
        if not code_cmd:
            return CheckResult("vscode", "VS Code", False, "未检测到")
        try:
            completed = subprocess.run(
                [code_cmd, "--version"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
                encoding="utf-8",
                errors="ignore",
            )
            version = completed.stdout.splitlines()[0] if completed.stdout else "已安装"
            return CheckResult("vscode", "VS Code", True, version)
        except (subprocess.SubprocessError, OSError):
            return CheckResult("vscode", "VS Code", False, "检测失败")

    def check_python(self) -> CheckResult:
        candidates = self._python_candidates()
        for exe in candidates:
            try:
                completed = subprocess.run(
                    [str(exe), "--version"],
                    capture_output=True,
                    text=True,
                    timeout=8,
                    check=False,
                    encoding="utf-8",
                    errors="ignore",
                )
                output = (completed.stdout or completed.stderr).strip()
                if completed.returncode == 0 and output:
                    return CheckResult("python", "Python 环境", True, output)
            except (subprocess.SubprocessError, OSError):
                continue
        return CheckResult("python", "Python 环境", False, "未检测到")

    def _python_candidates(self) -> list[str | Path]:
        candidates: list[str | Path] = []
        where_python = shutil.which("python")
        if where_python:
            candidates.append(where_python)
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Python\PythonCore\3.11\InstallPath") as key:
                install_path, _ = winreg.QueryValueEx(key, "")
                candidates.append(Path(install_path) / "python.exe")
        except OSError:
            pass
        return candidates

    def check_api(self) -> CheckResult:
        api = self.config.api
        base = api.get("base_url", "")
        key = api.get("api_key", "")
        model = api.get("model", "")
        verified = api.get("verified", False)
        if base and key and model:
            if verified:
                return CheckResult("api", "AI 模型 API", True, "已配置")
            return CheckResult("api", "AI 模型 API", False, "待测试")
        return CheckResult("api", "AI 模型 API", False, "待填写")

    def check_target_folder(self) -> CheckResult:
        target = self.config.target_folder
        if target and Path(target).exists():
            return CheckResult("target", "目标文件夹", True, target)
        return CheckResult("target", "目标文件夹", False, "待选择")


def validate_target_folder(path: str) -> tuple[bool, str]:
    if not path.strip():
        return False, "请选择目标文件夹。"
    target = Path(path)
    if any(char in str(target.name) for char in '<>:"|?*'):
        return False, "路径包含非法字符，请重新选择。"
    if not target.exists():
        return False, "目标文件夹不存在。"
    if not os.access(target, os.W_OK):
        return False, "目标文件夹不可写，请检查权限。"
    return True, ""
