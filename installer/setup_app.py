"""
安装向导 - Agent Launcher 安装程序
单文件 PySide6 安装向导。
功能：选择目录 → 创建 AgentLauncher 子文件夹 → 复制文件 → 桌面快捷方式 → 控制面板注册 → 可选清理安装包
"""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import winreg
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWizard,
    QWizardPage,
)

# ── 常量 ──────────────────────────────────────────────────
PRIMARY = "#1677FF"
PRIMARY_HOVER = "#4096FF"
PRIMARY_PRESSED = "#0958D9"
BG = "#F7F8FA"
TEXT = "#1F1F1F"
TEXT_SECONDARY = "#595959"
FONT_FAMILY = "Microsoft YaHei UI"
APP_NAME = "Agent Launcher"
APP_DISPLAY_NAME = "Agent Launcher（智能体部署工作台）"
PUBLISHER = "Chen Yuhua"
FOLDER_NAME = "AgentLauncher"

LICENSE_TEXT = """软件使用协议

本软件（Agent Launcher 智能体部署工作台）由陈宇华开发，仅供部门内部使用。

使用条款：
1. 本软件仅限授权部门内部人员安装和使用，不得对外分发。
2. 禁止对本软件进行反编译、破解或任何形式的逆向工程。
3. 本软件按"现状"提供，不提供任何明示或暗示的担保。
4. 开发者不对因使用本软件造成的任何直接或间接损失承担责任。
5. 保留所有未明确授予的权利。

如您同意以上条款，请点击「下一步」继续安装。"""


def _app_dir() -> Path:
    """获取安装源文件夹。frozen 时从 MEIPASS 读，否则从项目根读。"""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "app"
    return Path(__file__).resolve().parent.parent / "app"


def _icon_path() -> Path | None:
    """获取图标路径。frozen 时从 MEIPASS 读。"""
    if getattr(sys, "frozen", False):
        p = Path(sys._MEIPASS) / "assets" / "icon.ico"
        if p.exists():
            return p
    p = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
    return p if p.exists() else None


def _installer_path() -> Path | None:
    """获取正在运行的安装程序 exe 路径（frozen 时有效）。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve()
    return None


# ── 样式 ──────────────────────────────────────────────────
STYLESHEET = f"""
QWizard {{
    background: {BG};
}}
QWizardPage {{
    background: {BG};
}}
QPushButton {{
    background: {PRIMARY};
    color: white;
    border: none;
    border-radius: 6px;
    padding: 8px 24px;
    font-family: "{FONT_FAMILY}";
    font-size: 14px;
}}
QPushButton:hover {{
    background: {PRIMARY_HOVER};
}}
QPushButton:pressed {{
    background: {PRIMARY_PRESSED};
}}
QPushButton:disabled {{
    background: #D9D9D9;
    color: #BFBFBF;
}}
QPushButton#cancelBtn {{
    background: white;
    color: {TEXT_SECONDARY};
    border: 1px solid #D9D9D9;
}}
QPushButton#cancelBtn:hover {{
    color: {PRIMARY};
    border-color: {PRIMARY};
}}
QPushButton#browseBtn {{
    background: white;
    color: {PRIMARY};
    border: 1px solid {PRIMARY};
    padding: 6px 16px;
}}
QPushButton#browseBtn:hover {{
    background: #E6F4FF;
}}
QLineEdit {{
    border: 1px solid #D9D9D9;
    border-radius: 4px;
    padding: 6px 12px;
    font-family: "{FONT_FAMILY}";
    font-size: 13px;
}}
QLineEdit:focus {{
    border-color: {PRIMARY};
}}
QProgressBar {{
    border: none;
    border-radius: 6px;
    background: #E8E8E8;
    height: 8px;
    text-align: center;
}}
QProgressBar::chunk {{
    background: {PRIMARY};
    border-radius: 6px;
}}
QLabel#titleLabel {{
    font-family: "{FONT_FAMILY}";
    font-size: 22px;
    font-weight: bold;
    color: {TEXT};
}}
QLabel#subtitleLabel {{
    font-family: "{FONT_FAMILY}";
    font-size: 14px;
    color: {TEXT_SECONDARY};
}}
QLabel#pathLabel {{
    font-family: "{FONT_FAMILY}";
    font-size: 13px;
    color: {TEXT_SECONDARY};
    background: #F5F5F5;
    border: 1px solid #D9D9D9;
    border-radius: 4px;
    padding: 8px 12px;
}}
QTextEdit {{
    border: 1px solid #D9D9D9;
    border-radius: 4px;
    font-family: "Consolas";
    font-size: 12px;
    background: white;
}}
QCheckBox {{
    font-family: "{FONT_FAMILY}";
    font-size: 13px;
    color: {TEXT_SECONDARY};
}}
"""


# ── 安装日志 ─────────────────────────────────────────────

_INSTALL_LOG: Path | None = None


def _init_log() -> None:
    global _INSTALL_LOG
    _INSTALL_LOG = Path(tempfile.gettempdir()) / "AgentLauncher_install.log"


def _log(msg: str) -> None:
    """写入安装日志（%TEMP%\\AgentLauncher_install.log）。"""
    if _INSTALL_LOG is None:
        _init_log()
    try:
        with open(_INSTALL_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except OSError:
        pass


# ── GUID 辅助结构 ────────────────────────────────────────

class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", wintypes.BYTE * 8),
    ]


# ── 桌面路径 ─────────────────────────────────────────────

def _desktop_dir() -> Path:
    """通过 Windows Known Folder API 获取真实桌面路径（不受 OneDrive 重定向干扰）。"""
    try:
        FOLDERID_Desktop = _GUID(
            0xB4BFCC3A, 0xDB2C, 0x424C,
            (0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41),
        )
        p_path = ctypes.c_wchar_p()
        hr = ctypes.windll.shell32.SHGetKnownFolderPath(
            ctypes.byref(FOLDERID_Desktop), 0, None, ctypes.byref(p_path),
        )
        if hr == 0 and p_path.value:
            desktop = Path(p_path.value)
            _log(f"桌面路径 (SHGetKnownFolderPath): {desktop}")
            return desktop
    except Exception as exc:
        _log(f"SHGetKnownFolderPath 失败: {exc}")

    # 回退
    home = Path(os.environ.get("USERPROFILE", "."))
    fallback = home / "Desktop"
    _log(f"桌面路径 (回退): {fallback}")
    return fallback


# ── 快捷方式（IShellLink + IPersistFile / ctypes） ──────

# 预计算 GUID 常量
_CLSID_ShellLink = _GUID(
    0x00021401, 0x0000, 0x0000,
    (0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46),
)
_IID_IShellLinkW = _GUID(
    0x000214F9, 0x0000, 0x0000,
    (0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46),
)
_IID_IPersistFile = _GUID(
    0x0000010B, 0x0000, 0x0000,
    (0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46),
)


def _create_shortcut(target_exe: Path, shortcut: Path, working_dir: Path, icon_path: Path | None = None) -> bool:
    """使用 Windows IShellLink COM 接口创建 .lnk（纯 ctypes，不依赖 PowerShell）。

    icon_path: 可选独立图标；用于 .lnk 目标为 .vbs 时取 .exe 的图标。默认 = target_exe。
    """
    ole32 = ctypes.windll.ole32
    shell32 = ctypes.windll.shell32

    if icon_path is None:
        icon_path = target_exe

    # 初始化 COM（单线程公寓）
    ole32.CoInitialize(None)

    try:
        # ── 创建 IShellLinkW 实例 ──
        ppv = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(
            ctypes.byref(_CLSID_ShellLink), None, 1,  # CLSCTX_INPROC_SERVER
            ctypes.byref(_IID_IShellLinkW), ctypes.byref(ppv),
        )
        if hr < 0:
            _log(f"CoCreateInstance IShellLink 失败: 0x{hr & 0xFFFFFFFF:08X}")
            return False

        # IShellLinkW vtable
        vt = ctypes.cast(ppv, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]

        # 定义函数原型
        _STDMETHOD = ctypes.WINFUNCTYPE(wintypes.HRESULT, ctypes.c_void_p)
        _STDMETHOD_WSTR = ctypes.WINFUNCTYPE(wintypes.HRESULT, ctypes.c_void_p, wintypes.LPCWSTR)
        _STDMETHOD_WSTR_INT = ctypes.WINFUNCTYPE(wintypes.HRESULT, ctypes.c_void_p, wintypes.LPCWSTR, wintypes.INT)
        _STDMETHOD_INT = ctypes.WINFUNCTYPE(wintypes.HRESULT, ctypes.c_void_p, wintypes.INT)
        _STDMETHOD_GUID = ctypes.WINFUNCTYPE(wintypes.HRESULT, ctypes.c_void_p, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))
        _STDMETHOD_SAVE = ctypes.WINFUNCTYPE(wintypes.HRESULT, ctypes.c_void_p, wintypes.LPCWSTR, wintypes.BOOL)

        # ── IShellLinkW::SetPath (vtable index 20) ──
        set_path = _STDMETHOD_WSTR(vt[20])
        hr = set_path(ppv, str(target_exe))
        if hr < 0:
            _log(f"IShellLink.SetPath 失败: 0x{hr & 0xFFFFFFFF:08X}")

        # ── IShellLinkW::SetWorkingDirectory (index 9) ──
        set_wd = _STDMETHOD_WSTR(vt[9])
        set_wd(ppv, str(working_dir))

        # ── IShellLinkW::SetIconLocation (index 17) ──
        set_icon = _STDMETHOD_WSTR_INT(vt[17])
        set_icon(ppv, str(icon_path), 0)

        # ── IShellLinkW::SetShowCmd (index 15), SW_SHOWNORMAL=1 ──
        set_show = _STDMETHOD_INT(vt[15])
        set_show(ppv, 1)

        # ── IShellLinkW::SetDescription (index 7) ──
        set_desc = _STDMETHOD_WSTR(vt[7])
        set_desc(ppv, APP_DISPLAY_NAME)

        # ── QueryInterface → IPersistFile ──
        ppf = ctypes.c_void_p()
        qi = _STDMETHOD_GUID(vt[0])
        hr = qi(ppv, ctypes.byref(_IID_IPersistFile), ctypes.byref(ppf))
        if hr < 0:
            _log(f"QueryInterface IPersistFile 失败: 0x{hr & 0xFFFFFFFF:08X}")
            _release = _STDMETHOD(vt[2])
            _release(ppv)
            return False

        # ── IPersistFile::Save (index 6) ──
        pf_vt = ctypes.cast(ppf, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        save = _STDMETHOD_SAVE(pf_vt[6])
        hr = save(ppf, str(shortcut), True)
        if hr < 0:
            _log(f"IPersistFile.Save 失败: 0x{hr & 0xFFFFFFFF:08X}")

        # ── 释放接口 ──
        pf_release = _STDMETHOD(pf_vt[2])
        pf_release(ppf)
        isl_release = _STDMETHOD(vt[2])
        isl_release(ppv)

        if hr < 0:
            return False

        _log(f"快捷方式已创建: {shortcut}")
        return True

    except Exception as exc:
        _log(f"快捷方式创建异常: {exc}")
        return False
    finally:
        ole32.CoUninitialize()


# ── 注册表（控制面板添加/删除程序） ───────────────────────

def _register_uninstall(install_dir: Path, exe_path: Path) -> None:
    """在 HKCU 中注册卸载信息，使控制面板可识别。"""
    try:
        uninstall_cmd = f'cmd /c rmdir /s /q "{install_dir}"'
        shortcut = _desktop_dir() / f"{APP_DISPLAY_NAME}.lnk"
        if shortcut.exists():
            uninstall_cmd += f' & del /q "{shortcut}"'

        key_path = r"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\AgentLauncher"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "DisplayName",     0, winreg.REG_SZ, APP_DISPLAY_NAME)
            winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, uninstall_cmd)
            winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(install_dir))
            winreg.SetValueEx(key, "DisplayIcon",     0, winreg.REG_SZ, str(exe_path))
            winreg.SetValueEx(key, "Publisher",       0, winreg.REG_SZ, PUBLISHER)
            winreg.SetValueEx(key, "NoModify",        0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "NoRepair",        0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "DisplayVersion",  0, winreg.REG_SZ, "1.0")
    except OSError:
        pass  # 注册表写入失败不影响安装


# ── 安装后删除安装包 ─────────────────────────────────────

def _schedule_installer_cleanup(exe_path: str) -> None:
    """写一个 bat 文件并后台运行，等安装程序退出后删除 exe。"""
    bat_content = (
        f"@echo off\n"
        f":loop\n"
        f"timeout /t 1 /nobreak >nul\n"
        f'del /f /q "{exe_path}" 2>nul\n'
        f'if exist "{exe_path}" goto loop\n'
        f'del /f /q "%~f0"\n'
    )
    bat_path = Path(tempfile.gettempdir()) / "_agent_launcher_cleanup.bat"
    bat_path.write_text(bat_content, encoding="ascii")
    # DETACHED_PROCESS | CREATE_NO_WINDOW
    subprocess.Popen(["cmd", "/c", str(bat_path)], creationflags=0x08000008, close_fds=True)


# ── 安装线程 ──────────────────────────────────────────────

class InstallThread(QThread):
    progress = Signal(int)
    status = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, source: Path, target_dir: Path) -> None:
        super().__init__()
        self.source = source
        self.target_dir = target_dir

    def run(self) -> None:
        try:
            _init_log()
            _log(f"安装开始 — 源: {self.source} → 目标: {self.target_dir}")

            if not self.source.exists():
                msg = f"未找到安装源: {self.source}"
                _log(f"错误: {msg}")
                self.finished.emit(False, msg)
                return

            self.target_dir.mkdir(parents=True, exist_ok=True)

            files = list(self.source.rglob("*"))
            total = len(files)
            for i, src in enumerate(files, 1):
                rel = src.relative_to(self.source)
                dst = self.target_dir / rel
                if src.is_dir():
                    dst.mkdir(parents=True, exist_ok=True)
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                pct = int(i / total * 75)
                self.progress.emit(pct)
                self.status.emit(f"正在复制: {rel}")

            # 写入 VBS 无窗口启动器（消控制台闪现 + 关联 exe 图标）
            self.progress.emit(78)
            self.status.emit("正在创建启动入口...")
            main_exe = self.target_dir / "FinanceReconAgentLauncher.exe"
            launcher_vbs = self.target_dir / "AgentLauncher.vbs"
            launcher_vbs.write_text(
                'CreateObject("Wscript.Shell").Run """FinanceReconAgentLauncher.exe""", 0, False\r\n',
                encoding="gbk",
            )
            _log(f"VBS 启动器已创建: {launcher_vbs}")

            # 创建桌面快捷方式（指向 .vbs，图标取自 .exe）
            self.progress.emit(85)
            self.status.emit("正在创建桌面快捷方式...")
            desktop = _desktop_dir()
            shortcut = desktop / f"{APP_DISPLAY_NAME}.lnk"

            if _create_shortcut(launcher_vbs, shortcut, self.target_dir, icon_path=main_exe):
                self.status.emit("桌面快捷方式已创建")
                _log(f"快捷方式创建成功: {shortcut}")
            else:
                self.status.emit(f"⚠ 快捷方式创建失败，详见: {_INSTALL_LOG}")
                _log("快捷方式创建失败 — 请检查日志")

            # 注册到控制面板
            self.progress.emit(95)
            self.status.emit("正在注册应用程序...")
            _register_uninstall(self.target_dir, main_exe)

            self.progress.emit(100)
            self.status.emit("安装完成！")
            _log("安装完成")
            self.finished.emit(True, "")
        except Exception as exc:
            _log(f"安装异常: {exc}")
            self.finished.emit(False, str(exc))


# ── 页面 ──────────────────────────────────────────────────

class WelcomePage(QWizardPage):
    def __init__(self) -> None:
        super().__init__()
        self.setTitle("")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(16)

        title = QLabel(f"欢迎使用 {APP_DISPLAY_NAME} 安装向导")
        title.setObjectName("titleLabel")
        layout.addWidget(title)

        subtitle = QLabel(
            "本向导将引导您完成智能体部署工作台的安装。\n\n"
            "• 选择安装目录（自动创建 AgentLauncher 子文件夹）\n"
            "• 复制程序文件\n"
            "• 创建桌面快捷方式\n"
            "• 注册到控制面板（可正常卸载）\n\n"
            "请点击「下一步」继续。"
        )
        subtitle.setObjectName("subtitleLabel")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
        layout.addStretch()


class LicensePage(QWizardPage):
    def __init__(self) -> None:
        super().__init__()
        self.setTitle("")
        self.setSubTitle("请仔细阅读以下许可协议。")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 20, 40, 40)

        text = QTextEdit()
        text.setPlainText(LICENSE_TEXT)
        text.setReadOnly(True)
        layout.addWidget(text)


class DirectoryPage(QWizardPage):
    def __init__(self) -> None:
        super().__init__()
        self.setTitle("")
        self.setSubTitle("选择安装目录，程序将自动创建 AgentLauncher 子文件夹。")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 20, 40, 40)
        layout.setSpacing(12)

        hint = QLabel("安装目录：")
        hint.setObjectName("subtitleLabel")
        layout.addWidget(hint)

        row = QHBoxLayout()
        default = str(Path.home())
        self.path_label = QLabel(default)
        self.path_label.setObjectName("pathLabel")
        self.path_label.setWordWrap(True)
        row.addWidget(self.path_label, 1)

        browse = QPushButton("浏览...")
        browse.setObjectName("browseBtn")
        browse.clicked.connect(self._browse)
        row.addWidget(browse)
        layout.addLayout(row)

        self.folder_hint = QLabel(f"文件将安装到: {default}\\{FOLDER_NAME}")
        self.folder_hint.setObjectName("subtitleLabel")
        self.folder_hint.setStyleSheet(f"color: {PRIMARY}; padding-left: 4px;")
        layout.addWidget(self.folder_hint)

        layout.addStretch()
        self.registerField("install_path*", self.path_label, "text")

    def isComplete(self) -> bool:
        return bool(self.path_label.text())

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择安装目录", self.path_label.text())
        if folder:
            self.path_label.setText(folder)
            self.folder_hint.setText(f"文件将安装到: {folder}\\{FOLDER_NAME}")
            self.completeChanged.emit()


class InstallPage(QWizardPage):
    def __init__(self) -> None:
        super().__init__()
        self.setTitle("")
        self.setSubTitle("正在安装，请稍候...")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 20, 40, 40)
        layout.setSpacing(12)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("准备安装...")
        self.status_label.setObjectName("subtitleLabel")
        layout.addWidget(self.status_label)

        layout.addStretch()
        self._thread: InstallThread | None = None
        self._installed = False

    def initializePage(self) -> None:
        wizard = self.wizard()
        chosen = Path(wizard.field("install_path"))
        target = chosen / FOLDER_NAME
        source = _app_dir()
        self._thread = InstallThread(source, target)
        self._thread.progress.connect(self.progress_bar.setValue)
        self._thread.status.connect(self.status_label.setText)
        self._thread.finished.connect(self._on_finished)
        self._thread.start()

    def _on_finished(self, ok: bool, msg: str) -> None:
        if ok:
            self._installed = True
            self.completeChanged.emit()
        else:
            self.status_label.setText(f"安装失败: {msg}")

    def isComplete(self) -> bool:
        return self._installed


class FinishPage(QWizardPage):
    def __init__(self) -> None:
        super().__init__()
        self.setTitle("")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(16)

        self.title = QLabel("✅  安装完成！")
        self.title.setObjectName("titleLabel")
        layout.addWidget(self.title)

        self.subtitle = QLabel()
        self.subtitle.setObjectName("subtitleLabel")
        self.subtitle.setWordWrap(True)
        layout.addWidget(self.subtitle)

        self.cleanup_check = QCheckBox("安装完成后删除安装程序文件（节省约 320 MB 磁盘空间）")
        layout.addWidget(self.cleanup_check)

        layout.addStretch()

    def initializePage(self) -> None:
        wizard = self.wizard()
        chosen = Path(wizard.field("install_path"))
        install_dir = chosen / FOLDER_NAME
        self.subtitle.setText(
            f"Agent Launcher 已成功安装到：\n{install_dir}\n\n"
            "桌面上已创建快捷方式，双击即可启动。\n"
            "您也可以在控制面板的「程序和功能」中找到并卸载本程序。"
        )


# ── 主向导 ────────────────────────────────────────────────

class SetupWizard(QWizard):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_DISPLAY_NAME} 安装程序")
        self.setWizardStyle(QWizard.ModernStyle)
        self.setFixedSize(580, 470)
        self.setOption(QWizard.NoCancelButtonOnLastPage, True)

        icon_p = _icon_path()
        if icon_p:
            self.setWindowIcon(QIcon(str(icon_p)))

        self.setButtonText(QWizard.NextButton, "下一步 >")
        self.setButtonText(QWizard.BackButton, "< 上一步")
        self.setButtonText(QWizard.FinishButton, "完成")
        self.setButtonText(QWizard.CancelButton, "取消")

        cancel = self.button(QWizard.CancelButton)
        if cancel:
            cancel.setObjectName("cancelBtn")

        self._finish = FinishPage()

        self.addPage(WelcomePage())
        self.addPage(LicensePage())
        self.addPage(DirectoryPage())
        self.addPage(InstallPage())
        self.addPage(self._finish)

        self.finished.connect(self._on_finished)

    def _on_finished(self, result: int) -> None:
        """用户点击完成后，如果勾选了清理，则计划删除安装包。"""
        if result == QDialog.DialogCode.Accepted and self._finish.cleanup_check.isChecked():
            installer = _installer_path()
            if installer and installer.exists():
                _log(f"用户选择清理安装包: {installer}")
                _schedule_installer_cleanup(str(installer))


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    app.setApplicationName("Agent Launcher Setup")
    icon_p = _icon_path()
    if icon_p:
        app.setWindowIcon(QIcon(str(icon_p)))
    wizard = SetupWizard()
    wizard.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
