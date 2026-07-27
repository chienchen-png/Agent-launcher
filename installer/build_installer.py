"""
构建安装包：将 dist/FinanceReconAgentLauncher/ 打包为单个安装程序 exe
输出：dist/AgentLauncher_Setup.exe（单文件，双击即可安装）
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
APP_SOURCE = DIST / "FinanceReconAgentLauncher"
SETUP_SCRIPT = ROOT / "installer" / "setup_app.py"
SETUP_OUTPUT = DIST / "AgentLauncher_Setup.exe"


def main() -> int:
    if not APP_SOURCE.exists():
        print(f"❌ 未找到 {APP_SOURCE}，请先运行 build.py")
        return 1

    # 清理旧产物
    for path in (ROOT / "build", ROOT / "Setup.spec"):
        if path.exists():
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
    # 删除旧的 --onedir 输出目录
    old_setup_dir = ROOT / "dist" / "AgentLauncher_Setup"
    if old_setup_dir.exists():
        shutil.rmtree(old_setup_dir)

    # 图标文件
    icon = ROOT / "assets" / "icon.ico"

    # 构建安装程序 exe — 单文件模式，app/ 和图标打包在 exe 内部
    print("🔨 正在构建单文件安装程序...")
    python_exe = sys.executable
    command = [
        python_exe, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--uac-admin",
        "--icon", str(icon),
        "--name", "AgentLauncher_Setup",
        "--add-data", f"{APP_SOURCE};app",
        "--add-data", f"{icon};assets",
        "--distpath", str(DIST),
        str(SETUP_SCRIPT),
    ]
    result = subprocess.run(command, cwd=str(ROOT), capture_output=False)
    if result.returncode != 0:
        print("❌ 安装程序构建失败")
        return result.returncode

    # 清理临时文件
    shutil.rmtree(ROOT / "build", ignore_errors=True)
    (ROOT / "AgentLauncher_Setup.spec").unlink(missing_ok=True)

    size_mb = SETUP_OUTPUT.stat().st_size / (1024 * 1024)
    print(f"\n✅ 安装包已生成: {SETUP_OUTPUT}")
    print(f"   单文件安装程序 (共 {size_mb:.0f} MB)")
    print(f"\n📤 直接发送 {SETUP_OUTPUT.name} 给对方即可。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
