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
        for candidate in self._vscode_candidates():
            try:
                completed = subprocess.run(
                    [candidate, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=8,
                    check=False,
                    encoding="utf-8",
                    errors="ignore",
                )
                if completed.returncode == 0:
                    version = completed.stdout.splitlines()[0] if completed.stdout else "已安装"
                    return CheckResult("vscode", "VS Code", True, version)
            except (subprocess.SubprocessError, OSError):
                continue
        return CheckResult("vscode", "VS Code", False, "未检测到")

    @staticmethod
    def _vscode_candidates() -> list[str]:
        candidates: list[str] = []
        code = shutil.which("code")
        if code:
            candidates.append(code)
        # 搜索 VS Code 常见安装目录（静默安装后 PATH 可能未刷新）
        for base in [
            os.environ.get("LOCALAPPDATA", ""),
            os.environ.get("ProgramFiles", ""),
        ]:
            if base:
                for sub in ["Microsoft VS Code", "Programs\\Microsoft VS Code"]:
                    for pe in ["bin\\code.cmd", "Code.exe"]:
                        p = Path(base) / sub / pe
                        if p.exists():
                            candidates.append(str(p))

        # 搜索 Windows 注册表中的安装路径
        try:
            for root_key, reg_path in [
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            ]:
                try:
                    with winreg.OpenKey(root_key, reg_path) as key:
                        for i in range(winreg.QueryInfoKey(key)[0]):
                            try:
                                subkey_name = winreg.EnumKey(key, i)
                                with winreg.OpenKey(key, subkey_name) as subkey:
                                    try:
                                        dn, _ = winreg.QueryValueEx(subkey, "DisplayName")
                                        if "visual studio code" in dn.lower():
                                            try:
                                                il, _ = winreg.QueryValueEx(subkey, "InstallLocation")
                                                c = str(Path(il) / "bin" / "code.cmd")
                                                ce = str(Path(il) / "Code.exe")
                                                if Path(ce).exists():
                                                    candidates.append(ce)
                                                if Path(c).exists():
                                                    candidates.append(c)
                                            except OSError:
                                                pass
                                    except OSError:
                                        continue
                            except OSError:
                                continue
                except OSError:
                    continue
        except ImportError:
            pass

        return candidates
        candidates.append(str(p))
        return candidates

    def check_python(self) -> CheckResult:
        for exe in self._python_candidates():
            try:
                # 用 -c 打印版本+路径，既验证可用性也拿到路径（存根返回 9009 自然被过滤）
                completed = subprocess.run(
                    [str(exe), "-c", "import sys; print(sys.version)"],
                    capture_output=True,
                    text=True,
                    timeout=8,
                    check=False,
                    encoding="utf-8",
                    errors="ignore",
                    creationflags=0x08000000 if os.name == "nt" else 0,
                )
                output = (completed.stdout or completed.stderr).strip()
                if completed.returncode == 0 and output:
                    ver = output.splitlines()[0] if output else "已安装"
                    return CheckResult("python", "Python 环境", True, ver)
            except (subprocess.SubprocessError, OSError):
                continue
        return CheckResult("python", "Python 环境", False, "未检测到")

    def _python_candidates(self) -> list[str | Path]:
        candidates: list[str | Path] = []

        # 1) PATH 上的 python / python3
        for name in ("python", "python3"):
            p = shutil.which(name)
            if p:
                candidates.append(p)

        # 2) Windows 注册表（多个版本）
        for version in ("3.14", "3.13", "3.12", "3.11", "3.10", "3.9"):
            for root_key, base_path in [
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Python\PythonCore"),
                (winreg.HKEY_CURRENT_USER,  r"SOFTWARE\Python\PythonCore"),
            ]:
                try:
                    with winreg.OpenKey(root_key, f"{base_path}\\{version}\\InstallPath") as key:
                        install_path, _ = winreg.QueryValueEx(key, "")
                        candidates.append(Path(install_path) / "python.exe")
                except OSError:
                    pass

        # 3) MSIX / Microsoft Store 安装路径
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        msix_roots = [
            Path(local_app_data) / "Microsoft" / "WindowsApps",
            Path(os.environ.get("ProgramFiles", "C:\\Program Files")) / "WindowsApps",
        ]
        for msix_root in msix_roots:
            if not msix_root.exists():
                continue
            try:
                for child in msix_root.iterdir():
                    name = child.name.lower()
                    if name.startswith("python") and name.endswith(".exe"):
                        # 排除 pythonw.exe（窗口版），优先 python.exe
                        if "pythonw" not in name:
                            candidates.append(child)
            except (PermissionError, OSError):
                continue

        # 4) Python launcher (py.exe)
        py_launcher = shutil.which("py")
        if py_launcher:
            candidates.append(py_launcher)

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
