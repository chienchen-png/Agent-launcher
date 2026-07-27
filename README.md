<p align="center">
  <img src="assets/icon.png" width="96" alt="Agent Launcher" />
</p>

<h1 align="center">🚀 Agent Launcher</h1>
<h3 align="center">智能体部署工作台 · 一键将 AI 助手部署到 VS Code</h3>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-blue?logo=python" alt="Python" />
  <img src="https://img.shields.io/badge/PySide6-6.11-green?logo=qt" alt="PySide6" />
  <img src="https://img.shields.io/badge/platform-Windows_10/11-lightgrey?logo=windows" alt="Platform" />
  <img src="https://img.shields.io/badge/license-MIT-yellow" alt="License" />
  <img src="https://img.shields.io/badge/version-1.1.0-blue" alt="Version" />
</p>

---

## 📖 这是什么？

**Agent Launcher** 是一款轻量级 Windows 桌面应用，专为**非技术背景的财务人员**设计。它将复杂的 AI 开发环境配置（VS Code、Python、API Key、知识库文件）封装成一个**"下一步，下一步"的傻瓜式向导**，让你在 3 分钟内完成 AI 财务助手的一键部署。

> 🎯 **一句话：把"装环境 + 配密钥 + 搬文件"变成点 3 次鼠标。**

---

## ✨ 核心功能

| 功能 | 说明 |
|:---|:---|
| 🔍 **智能体发现** | 自动扫描 Agents 目录中的 Agent，解析 README 信息展示在卡片列表中 |
| 📄 **PDF 预览** | 选中 Agent 后可查看完整的功能介绍文档（内嵌 PDF 阅读器，支持缩放/翻页） |
| 🔐 **邀请码登录** | 使用须知强制确认 + 邀请码验证，确保使用行为合法合规 |
| 🩺 **环境检测** | 自动检测 VS Code、Python、AI API 连通性、目标文件夹状态 |
| 📦 **一键安装** | 内置 VS Code 和 Python 安装包，点击按钮即可安装，弹窗内实时显示进度和日志 |
| 🔗 **API 配置** | 支持 OpenAI 兼容接口（DeepSeek / 通义千问 / 本地模型等），一键测试连通性 |
| 🧩 **扩展自动安装** | 部署时自动安装中文语言包、DeepSeek、Draw.io、Office Viewer 四个扩展 |
| 🛡️ **匿名访问** | `chat.allowAnonymousAccess` 配置，绕过 GitHub 登录，纯第三方 API 驱动聊天 |
| 🔧 **部署执行** | 三步自动化：复制 Agent 模板 → 写入 VS Code 配置 → 启动 VS Code + 安装扩展 |
| ❌ **取消回滚** | 部署/安装中途取消会自动清理已写入的文件，不留残留 |
| 🎨 **精美 UI** | 自定义 QSS 渲染，卡片动效、渐变加载条、安装进度弹窗、按钮光泽特效 |

---

## 🖥️ 界面预览

```
┌─────────────────────────────────────────────────────────┐
│  Agent Launcher（智能体部署工作台）              −  ✕  ↻ │
├──────────────┬──────────────────────────────────────────┤
│  智能体部署   │                                          │
│  工作台       │      选择 Agent                           │
│              │                                          │
│  ● 选择 Agent │  ┌──────────────────────────────┐        │
│  ○ 环境与配置 │  │ 🤖  Finance Recon Agent      │        │
│  ○ 部署执行   │  │  v2.3 · 财务智能校验助手      │        │
│  ○ 关于软件   │  │  一键导入/核对/修正/报告生成   │        │
│              │  │                    [查看介绍]  │        │
│              │  └──────────────────────────────┘        │
│              │                                          │
│              │         [下一步：环境与配置]               │
├──────────────┴──────────────────────────────────────────┤
│  v1.1.0                                                │
└─────────────────────────────────────────────────────────┘
```

---

## 🛠️ 技术栈

| 维度 | 选型 | 说明 |
|:---|:---|:---|
| **语言** | Python 3.11+ | 核心逻辑 + UI 层 |
| **GUI 框架** | PySide6 6.11 | Qt for Python，原生 Windows 风格 |
| **PDF 渲染** | PyMuPDF (fitz) | Agent 介绍文档的页级渲染 |
| **打包工具** | PyInstaller | `--onedir` 模式，输出为独立文件夹 |
| **API 协议** | OpenAI 兼容 | 支持 DeepSeek / 通义千问 / Ollama 等 |
| **动画引擎** | Qt Property Animation | OutCubic / InOutCubic 缓动曲线 |
| **架构模式** | MVC 变体 | core → pages → widgets 三层 |

---

## 📁 项目结构

```
测试版/
├── main.py                      # 入口：登录 → 主窗口
├── main_window.py               # 主窗口：侧边导航 + 4 页动态切换
├── build.py                     # PyInstaller 打包脚本
├── requirements.txt             # Python 依赖清单
├── .gitignore
├── 启动.bat                     # 开发环境批处理启动
├── 启动.vbs                     # 无窗口后台启动
│
├── assets/
│   ├── README.pdf               # Agent 介绍文档
│   └── style.qss                # 全局 QSS 样式表
│
├── config/
│   └── settings.json            # 用户配置（运行时生成）
│
├── core/                        # 核心业务逻辑层
│   ├── paths.py                 # 路径常量定义
│   ├── config_manager.py        # JSON 配置读写（原子写入）
│   ├── resources.py             # 首次运行资源同步
│   ├── agent_discovery.py       # Agent 发现 & README 解析
│   ├── env_checker.py           # 环境检测（VS Code/Python/API/目标路径）
│   ├── installer.py             # VS Code / Python 静默安装
│   ├── tasks.py                 # 后台任务（EnvCheck / Install / ApiTest）
│   ├── deploy_worker.py         # 部署线程（带取消 & 回滚）
│   └── vscode_manager.py        # VS Code settings.json 安全写入
│
├── pages/                       # 页面层（4+1 页面）
│   ├── login_page.py            # 邀请码验证 + 使用须知确认
│   ├── welcome_page.py          # Agent 选择 + PDF 预览（滑动切换）
│   ├── config_setup_page.py     # 环境检测 + API 配置（合并页）
│   ├── deploy_page.py           # 部署执行 + 日志终端
│   └── about_page.py            # 关于软件
│
├── widgets/                     # 可复用 UI 组件库
│   ├── animations.py            # 颜色插值 + 动画时长缩放
│   ├── animated_button.py       # 动效按钮（hover/press/shine）
│   ├── animated_card.py         # 动效卡片（hover 阴影 + 选中态）
│   ├── animated_stack.py        # 页面切换淡入动画
│   ├── loading_bar.py           # 渐变进度条（确定性动画）
│   ├── nav_bar.py               # 侧边导航栏
│   ├── pdf_viewer.py            # PyMuPDF 驱动的 PDF 阅读器
│   ├── progress_widgets.py      # 平滑进度条
│   └── status_indicator.py      # 颜色渐变状态指示灯
│
├── Agents/                      # 智能体（直接读取，启动器部署源）
│   └── Finance Recon Agent/     # 财务智能校验智能体
│
├── installer/                   # 安装包构建
│   ├── build_installer.py       # 单文件安装包构建脚本
│   └── setup_app.py             # 安装向导（PySide6）
│
├── Installers/                  # 离线安装包（首次运行时自动复制）
├── log/                         # 部署日志
└── dist/                        # 打包输出（构建时生成）
    ├── FinanceReconAgentLauncher/   # 主应用（--onedir 模式）
    └── AgentLauncher_Setup.exe      # 单文件安装包
```

---

## 🚀 快速开始

### 环境要求

- **操作系统**：Windows 10 / 11（64 位）
- **Python**：3.11 或更高版本
- **VS Code**：系统已安装或在向导中一键安装
- **Git**：可选（Agent 模板使用 Git 管理时需安装）

### 1. 克隆仓库

```bash
git clone https://github.com/chienchen-png/agent-launcher.git
cd agent-launcher
```

### 2. 创建虚拟环境

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 运行

**方式一：直接运行**
```bash
python main.py
```

**方式二：双击启动**（Windows 资源管理器）
- 双击 `启动.bat`（可见命令行窗口）
- 双击 `启动.vbs`（完全后台静默启动）

### 5. 打包为独立应用

```bash
python build.py
```
输出目录：`./dist/FinanceReconAgentLauncher/`

---

## � 工作流程

```mermaid
graph TB
    A[🚪 邀请码登录] --> B[📋 同意使用须知]
    B --> C{选择 Agent}
    C --> D[📄 查看功能介绍]
    D --> E[✅ 确认选择]
    E --> F[🔍 环境检测]
    F --> G{VS Code?}
    G -->|未安装| H[📦 一键安装]
    G -->|已安装| I{API 配置?}
    H --> I
    I -->|未配置| J[🔑 填写 API]
    J --> K[🧪 测试连接]
    I -->|已配置| L{目标文件夹?}
    K --> L
    L -->|未选择| M[📁 选择路径]
    L -->|已选择| N[🚀 开始部署]
    M --> N
    N --> O[📋 复制 Agent 文件]
    O --> P[⚙️ 写入 VS Code 全局配置]
    P --> Q[🌐 写入 BYOK 模型配置]
    Q --> R[💻 启动 VS Code 工作区]
    R --> S[🧩 自动安装 4 个扩展]
    S --> T[🔓 匿名访问自动激活]
    T --> U[🎉 部署完成]
```

---

## 🎨 设计系统

| Token | 色值 | 用途 |
|:---|:---|:---|
| `Primary` | `#1677FF` | 主按钮、链接、进度条 |
| `Primary Hover` | `#4096FF` | 主按钮悬停 |
| `Primary Pressed` | `#0958D9` | 主按钮按下 |
| `Background` | `#F7F8FA` | 全局背景 |
| `Card Background` | `#FFFFFF` | 卡片/面板背景 |
| `Text Primary` | `#1F1F1F` | 主标题文字 |
| `Text Secondary` | `#595959` | 正文文字 |
| `Text Muted` | `#8C8C8C` | 辅助提示文字 |
| `Success` | `#52C41A` | 通过状态 |
| `Warning` | `#FA8C16` | 待处理状态 |
| `Error` | `#FF4D4F` | 错误状态 |
| `Danger` | `#FF4D4F` | 危险操作按钮 |

**字体**：Microsoft YaHei UI（微软雅黑），全界面统一字体族。

**动效**：OutCubic / InOutCubic 缓动，180ms ~ 400ms 区间微交互。

---

## 🔌 API 兼容性

支持所有 **OpenAI 兼容接口**的模型服务商：

| 服务商 | Base URL | 模型示例 |
|:---|:---|:---|
| DeepSeek | `https://api.deepseek.com` | `deepseek-v4-pro` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| Ollama (本地) | `http://localhost:11434/v1` | `qwen2.5:7b` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o` |
| 自定义 | 任意兼容端点 | 任意兼容模型 |

---

## 📦 打包说明

构建脚本 `build.py` 使用 PyInstaller 打包：

```bash
python build.py
```

打包配置：
- **模式**：`--onedir`（独立文件夹，启动快，杀软误报低），使用 `--collect-all` 强制打包所有包
- **资源**：自动复制 `assets/`、`Agents/`、`Installers/`
- **产物**：`dist/FinanceReconAgentLauncher/` 可直接分发

> ⚠️ **注意**：`Installers/` 目录下的安装包（约 150MB+）不会被 Git 追踪，打包前请手动放入。

### 构建安装包

```bash
python installer/build_installer.py
```
输出：`dist/AgentLauncher_Setup.exe`（约 408MB 单文件安装包，内含安装向导）

---

## 🆕 v1.1.0 更新说明

| 更新 | 说明 |
|------|------|
| 📊 **安装进度弹窗** | VS Code 安装时弹窗内实时显示带百分比的进度条 + 深色日志终端追尾 |
| ❌ **取消安装** | 安装过程中可随时点击「取消安装」按钮，安全终止子进程 |
| 🔄 **不确定进度模式** | 长时间任务（检测/安装）顶部进度条来回扫动，区分检测和安装两个阶段 |
| 🛡️ **BYOK 零 Copilot 依赖** | 通过 `chatLanguageModels.json` + `customendpoint` 配置，纯第三方 API 驱动 |
| 🔓 **匿名访问** | `chat.allowAnonymousAccess` 自动激活，新电脑无需 GitHub 登录即可使用聊天 |
| 🤖 **双模型部署** | 自动配置 `deepseek-v4-pro`（主模型）+ `deepseek-v4-flash`（快速模型） |
| 🧩 **扩展自动安装** | 中文语言包 + DeepSeek for Copilot + Draw.io + Office Viewer 一键安装 |
| 🖥️ **桌面快捷方式** | 安装完毕后自动在桌面创建 VS Code 快捷方式 |
| 🔍 **智能路径检测** | 注册表扫描 + 自定义路径搜索，安装后准确定位 VS Code |
| 🌐 **中文界面** | 部署后自动安装语言包，第二次启动即显示中文界面 |

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目基于 **MIT License** 开源。详见 [LICENSE](LICENSE) 文件。

---

## 📮 联系方式

- 📞 电话：15049255781
- 📧 邮箱：42416011@swufe.edu.cn

---

<p align="center">
  <sub>Made with ❤️ · Agent Launcher v1.1.0 · 让 AI 部署不再有门槛</sub>
</p>
