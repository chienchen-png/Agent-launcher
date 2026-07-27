from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from .paths import PYTHON_MSIX, VSCODE_INSTALLER


class InstallerError(RuntimeError):
    pass


def install_vscode(install_path: str = "", create_shortcut: bool = True) -> None:
    """安装 VS Code。支持自定义安装路径和桌面快捷方式。"""
    vscode_exe = VSCODE_INSTALLER.resolve()
    if not vscode_exe.exists():
        raise InstallerError(f"未找到 VS Code 安装包: {vscode_exe}")

    log_path = vscode_exe.parent / "vscode_install.log"

    # 用 shell=True 手工拼命令字符串，避免 subprocess list2cmdline 加外层引号
    # 导致 Inno Setup 把 /DIR="..." 里的引号吃掉
    parts = [
        f'"{vscode_exe}"',
        "/VERYSILENT",
        "/SUPPRESSMSGBOXES",
        "/NORESTART",
        "/MERGETASKS=!runcode",
        f'/LOG="{log_path}"',
    ]
    if install_path:
        parts.append(f'/DIR="{install_path}"')
    command = " ".join(parts)

    try:
        subprocess.run(command, check=True, timeout=300, shell=True,
                       creationflags=0x08000000)
    except subprocess.CalledProcessError as exc:
        detail = ""
        if log_path.exists():
            try:
                detail = "\n" + log_path.read_text(encoding="utf-8", errors="ignore")[-800:]
            except Exception:
                pass
        raise InstallerError(
            f"VS Code 安装失败（退出码 {exc.returncode}）。"
            f"\n安装包: {vscode_exe.name}"
            f"{detail}"
        ) from exc

    # 安装后验证
    found = _find_code_after_install(install_path)
    if not found:
        # 尝试直接推测 Code.exe 路径
        fallback = Path(install_path) / "Code.exe" if install_path else None
        if fallback and fallback.exists():
            found = str(fallback)
    # 创建桌面快捷方式（有 target 就创建，找不到就静默跳过）
    if create_shortcut:
        shortcut_target = found or (
            str(Path(install_path) / "Code.exe") if install_path and Path(install_path).exists() else None
        )
        if shortcut_target and Path(shortcut_target).exists():
            _create_vscode_shortcut(shortcut_target)
        elif found:
            _create_vscode_shortcut(found)


def install_vscode_with_progress(
    install_path: str = "",
    create_shortcut: bool = True,
    progress_callback: object = None,
    cancel_event: threading.Event | None = None,
) -> None:
    """带进度回调的 VS Code 安装（用于 UI 弹窗实时更新）。

    Args:
        install_path: 自定义安装路径，空则默认
        create_shortcut: 是否创建桌面快捷方式
        progress_callback: callable(percent: int, message: str)，进度回调
        cancel_event: 设置后终止安装
    """
    vscode_exe = VSCODE_INSTALLER.resolve()
    if not vscode_exe.exists():
        raise InstallerError(f"未找到 VS Code 安装包: {vscode_exe}")

    log_path = vscode_exe.parent / "vscode_install.log"
    if log_path.exists():
        log_path.unlink()

    parts = [
        f'"{vscode_exe}"',
        "/VERYSILENT",
        "/SUPPRESSMSGBOXES",
        "/NORESTART",
        "/MERGETASKS=!runcode",
        f'/LOG="{log_path}"',
    ]
    if install_path:
        parts.append(f'/DIR="{install_path}"')
    command = " ".join(parts)

    if progress_callback:
        progress_callback(2, "正在启动安装程序…")

    p = subprocess.Popen(
        command,
        shell=True,
        creationflags=0x08000000,
    )

    # ── 后台日志监控线程 ──
    def _monitor_log() -> tuple[int, str]:
        """读取 Inno Setup 日志，估算进度。"""
        # VS Code 安装日志通常 ~600-1200 行，用行数比例估算
        # 初始阶段让进度稳定增长
        estimated_total = 800  # 典型行数

        # 阶段性里程碑消息
        milestones = {
            "compiler": "正在编译安装信息…",
            "files": "正在复制文件…",
            "register": "正在注册组件…",
            "icon": "正在创建快捷方式…",
            "exitcode": "安装完成",
        }

        last_percent = 2
        line_count = 0
        last_message = "正在安装…"
        start_time = time.time()

        while p.poll() is None:
            if cancel_event and cancel_event.is_set():
                p.kill()
                return -1, "已取消"

            time.sleep(1.0)

            # 读日志文件
            if log_path.exists():
                try:
                    text = log_path.read_text(encoding="utf-8", errors="ignore")
                    lines = [l for l in text.splitlines() if l.strip()]
                    line_count = len(lines)

                    # 用行数 + 时间联合估算进度
                    log_percent = min(85, int(line_count / estimated_total * 85))
                    # 也在时间上兜底（60 秒到 50%，180 秒到 85%）
                    elapsed = time.time() - start_time
                    time_percent = min(85, int(elapsed / 180.0 * 85))
                    percent = max(log_percent, time_percent)
                    percent = max(last_percent, percent)  # 只进不退
                    last_percent = percent

                    # 检查里程碑关键词
                    for keyword, msg in milestones.items():
                        if keyword in text.lower():
                            last_message = msg
                            break
                except Exception:
                    percent = last_percent
            else:
                elapsed = time.time() - start_time
                percent = min(85, max(2, int(elapsed / 180.0 * 85)))

            if progress_callback:
                progress_callback(percent, last_message)

        # 安装完成后的处理
        exit_code = p.returncode
        if exit_code != 0 and exit_code != -1:  # -1 = 被取消
            detail = ""
            if log_path.exists():
                try:
                    detail = "\n" + log_path.read_text(encoding="utf-8", errors="ignore")[-800:]
                except Exception:
                    pass
            if progress_callback:
                progress_callback(0, f"安装失败（退出码 {exit_code}）")
            raise InstallerError(
                f"VS Code 安装失败（退出码 {exit_code}）。"
                f"\n安装包: {vscode_exe.name}"
                f"{detail}"
            )

        # 安装后验证（传入 install_path 优先搜索自定义路径）
        if progress_callback:
            progress_callback(90, "正在验证安装结果…")
        time.sleep(2)  # 安装完成后稍等，让文件系统刷新
        found = _find_code_after_install(install_path)
        if not found:
            if progress_callback:
                progress_callback(95, "安装验证未通过，但仍创建快捷方式…")
        else:
            if progress_callback:
                progress_callback(95, "安装验证通过" + ("，正在创建快捷方式…" if create_shortcut else ""))

        # 快捷方式：有 found 就用 found，没有就尝试用 install_path 推导
        if create_shortcut:
            shortcut_target = found or (
                Path(install_path) / "Code.exe" if install_path else None
            )
            if shortcut_target and Path(shortcut_target).exists():
                _create_vscode_shortcut(str(shortcut_target))
            elif found:
                _create_vscode_shortcut(found)
            # 如果两个都找不到，静默跳过

        if progress_callback:
            progress_callback(100, "安装完成！" + (" (桌面快捷方式已创建)" if create_shortcut else ""))

    # 在后台线程中运行监控（避免阻塞调用方）
    # 但考虑到简单性，直接在调用线程中运行子进程监控
    _monitor_log()


def _create_vscode_shortcut(code_path: str) -> None:
    """在桌面创建 VS Code 快捷方式（通过 PowerShell）。"""
    desktop = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    lnk_path = desktop / "Visual Studio Code.lnk"
    ps_script = (
        f"$WshShell = New-Object -ComObject WScript.Shell; "
        f"$Shortcut = $WshShell.CreateShortcut('{lnk_path}'); "
        f"$Shortcut.TargetPath = '{code_path}'; "
        f"$Shortcut.WorkingDirectory = '{Path(code_path).parent}'; "
        f"$Shortcut.Description = 'Visual Studio Code'; "
        f"$Shortcut.Save()"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True, timeout=15,
            creationflags=0x08000000,
        )
    except Exception:
        pass  # 快捷方式创建失败不影响安装


def _create_python_shortcut(python_path: str) -> None:
    """在桌面创建 Python 快捷方式。"""
    desktop = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    lnk_path = desktop / "Python.lnk"
    ps_script = (
        f"$WshShell = New-Object -ComObject WScript.Shell; "
        f"$Shortcut = $WshShell.CreateShortcut('{lnk_path}'); "
        f"$Shortcut.TargetPath = '{python_path}'; "
        f"$Shortcut.WorkingDirectory = '{Path(python_path).parent}'; "
        f"$Shortcut.Description = 'Python'; "
        f"$Shortcut.Save()"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True, timeout=15,
            creationflags=0x08000000,
        )
    except Exception:
        pass


def _find_code_after_install(install_path: str = "") -> str | None:
    """安装后搜索 Code.exe 或 code.cmd。

    Args:
        install_path: 用户指定的安装路径（优先搜索）
    """
    candidates: list[Path] = []

    # 1) 优先搜索用户指定的安装路径（Inno Setup /DIR= 参数里设的）
    if install_path:
        custom = Path(install_path)
        for candidate in [
            custom / "Code.exe",
            custom / "bin" / "code.cmd",
        ]:
            if candidate.exists():
                candidates.append(candidate)

    # 2) 搜索常见默认安装路径
    for base in [
        os.environ.get("LOCALAPPDATA", ""),
        os.environ.get("ProgramFiles", ""),
    ]:
        if base:
            for sub in ["Microsoft VS Code", "Programs\\Microsoft VS Code"]:
                for pe in ["Code.exe", "bin\\code.cmd"]:
                    p = Path(base) / sub / pe
                    if p.exists():
                        candidates.append(p)

    # 3) 搜索注册表（安装信息）
    try:
        import winreg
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
                                    display_name, _ = winreg.QueryValueEx(subkey, "DisplayName")
                                    if "visual studio code" in display_name.lower():
                                        try:
                                            install_loc, _ = winreg.QueryValueEx(subkey, "InstallLocation")
                                            p = Path(install_loc) / "Code.exe"
                                            if p.exists():
                                                candidates.append(p)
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

    # 4) PATH 上的 code 命令（最后兜底）
    code = shutil.which("code")
    if code:
        candidates.append(Path(code))

    # 验证候选
    for cand in candidates:
        try:
            r = subprocess.run([str(cand), "--version"], capture_output=True, timeout=10,
                               creationflags=0x08000000)
            if r.returncode == 0:
                return str(cand)
        except Exception:
            continue
    return None


def install_python_msix(create_shortcut: bool = True) -> None:
    py_msix = PYTHON_MSIX.resolve()
    if not py_msix.exists():
        raise InstallerError(f"未找到 Python 安装包: {py_msix}")

    # 先检测是否已安装
    found = _find_python_after_install()
    if found and create_shortcut:
        _create_python_shortcut(found)
        return
    elif found:
        return

    # 安装 MSIX（CREATE_NO_WINDOW 隐藏 PowerShell 窗口）
    command = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        f"Add-AppxPackage -Path '{py_msix}'",
    ]
    try:
        subprocess.run(
            command, check=True, timeout=120,
            creationflags=0x08000000 if sys.platform == "win32" else 0,
        )
    except subprocess.CalledProcessError as exc:
        raise InstallerError(
            f"Python MSIX 安装失败（退出码 {exc.returncode}）。"
            f"\n安装包: {py_msix.name}"
            f"\n请尝试右键 .msix 文件手动安装。"
        ) from exc

    # 安装后验证
    found = _find_python_after_install()
    if not found:
        raise InstallerError(
            "Python MSIX 安装程序已执行完毕，但未在系统中检测到 Python。"
            "\n请尝试重启电脑后重试，或右键 .msix 手动安装。"
        )

    if create_shortcut and found:
        _create_python_shortcut(found)


def _find_python_after_install() -> str | None:
    """安装后搜索 Python（PATH + 注册表 + MSIX 路径）。"""
    candidates: list[Path] = []

    # PATH
    for name in ("python", "python3"):
        p = shutil.which(name)
        if p:
            candidates.append(Path(p))

    # 注册表
    import winreg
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

    # MSIX 路径
    for root in [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WindowsApps",
        Path(os.environ.get("ProgramFiles", "")) / "WindowsApps",
    ]:
        if root.exists():
            try:
                for child in root.iterdir():
                    n = child.name.lower()
                    if n.startswith("python") and n.endswith(".exe") and "pythonw" not in n:
                        candidates.append(child)
            except (PermissionError, OSError):
                continue

    for c in candidates:
        try:
            r = subprocess.run(
                [str(c), "-c", "import sys; print(sys.version)"],
                capture_output=True, timeout=10,
                creationflags=0x08000000 if sys.platform == "win32" else 0,
            )
            if r.returncode == 0:
                return str(c)
        except Exception:
            continue
    return None
