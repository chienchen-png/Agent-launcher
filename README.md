# Agent Launcher

![Windows 10/11](https://img.shields.io/badge/Windows_10%2F11-0078D4?style=flat)
![Python 3.11+](https://img.shields.io/badge/Python_3.11%2B-3776AB?style=flat&logo=python&logoColor=white)
![PySide6 6.11.1](https://img.shields.io/badge/PySide6_6.11.1-287B47?style=flat&logo=qt&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-B33C35?style=flat)
![PyInstaller](https://img.shields.io/badge/PyInstaller-40516B?style=flat)
[![License MIT](https://img.shields.io/badge/License-MIT-blue.svg)](#许可证)

**面向 Windows 的 VS Code 智能体部署工具，适用于无法直连 GitHub 的企业办公环境。**

财务部门要把同一套 AI 对账流程交给几十名同事。每个人都要安装软件、配置模型、复制业务规则和工具脚本，最后还要确认 VS Code 打开了正确的工作区。只要其中一步不同，同事们看到的助手和能执行的任务就可能不同。

Agent Launcher 把这些步骤放进一个桌面向导。团队提前打包工作流，使用者填写可访问的模型地址和 API Key，选好目录后点击「开始部署」。在支持免登录聊天的 VS Code 环境中，员工可以使用第三方模型，**无需为此登录 GitHub，也无需为了连接 GitHub 而使用 VPN**。

![Agent Launcher 的配置页面，集中管理运行环境、模型接口和目标目录](docs/screenshots/config.png)

## 项目背景

我做这个工具时，想验证一个想法：VS Code 能否承担一部分原本在 Office 中完成的日常工作？

在同一个工作区里，员工可以用 Markdown 整理记录，让 AI 生成 HTML 汇报页面，用脚本处理 CSV，再通过扩展查看 SQLite 或 MySQL 数据。文档、数据、处理脚本和业务规则可以保存在一起。下个月重做同一份报告时，团队可以沿用上个月的处理流程。

推广时的难点在于配置。熟悉业务的人未必熟悉 JSON、扩展 ID 和模型接口。这个项目把可重复的配置工作交给部署程序，把业务差异留在 Agent、Skills 和脚本中。仓库提供的具体案例是财务填充与校验，数据库浏览等其他办公场景需要另配扩展。

## 网络与账号要求

无法访问 GitHub 时，仍可从本地安装包部署工作区。扩展下载和模型调用是否可用，需要分别检查。

| 资源 | 当前版本的处理方式 | 受限网络中的准备工作 |
| --- | --- | --- |
| GitHub | 从本地复制 Agent 和 Skills，不在部署时克隆仓库 | 通过企业内部渠道分发安装包或完整源码 |
| VS Code 与 Python | 调用随包提供的 VS Code 安装程序和 Python 安装管理器 | 检查安装资源是否齐全，并确认 Python 解释器可用 |
| VS Code 扩展市场 | 使用 `code --install-extension` 按 ID 安装四个预设扩展 | 市场不可达时，由 IT 预装扩展或分发经过审核的 [VSIX 文件](https://code.visualstudio.com/docs/configure/extensions/extension-marketplace#_install-from-a-vsix) |
| 模型服务 | 通过配置的 Base URL 和 API Key 请求模型 | 确认目标电脑能访问兼容的模型接口，并具备调用权限 |

### 免 GitHub 登录的适用范围

Launcher 自身使用邀请码。进入工作台后，程序将自备密钥（[BYOK](https://code.visualstudio.com/blogs/2026/06/18/byok-vscode)）的模型配置写入 `chatLanguageModels.json`，并在 VS Code 设置中启用 `chat.allowAnonymousAccess`。聊天请求使用模型服务商的授权，实际可用性取决于 VS Code 版本、扩展和组织策略。需要 GitHub 身份的其他服务仍有各自的登录要求。

如果电脑完全不能访问外网，需要提前准备好运行环境、扩展和内网可用的模型服务。当前程序按扩展 ID 联网安装，没有内置 VSIX 批量安装或本地模型推理服务。

## 安装与部署

已有团队分发的 `AgentLauncher_Setup.exe` 时，运行安装向导即可。使用仓库源码时，请参考下方的[源码运行与打包](#源码运行与打包)。

| Windows 安装向导 | Agent 选择 |
| --- | --- |
| ![Windows 安装向导首页](docs/screenshots/installer.png) | ![工作台中的财务智能体及其介绍入口](docs/screenshots/agents.png) |

1. **选择 Agent**。启动工作台，阅读使用须知并完成邀请码验证，查看 Finance Recon Agent 的功能说明。
2. **检查环境**。在配置页点击「重新检测」，检查 VS Code 和 Python。缺少组件时，可调用随包提供的安装程序。
3. **配置模型**。点击「填写配置」，输入 Base URL、API Key 和模型名称，点击「测试连接」并保存。默认主模型为 `deepseek-v4-pro`，程序还会写入 `deepseek-v4-flash` 配置。使用内部接口时，需确认服务支持相应的模型标识。
4. **选择目标目录**。选择用于存放工作区的父目录，点击「重新检测」。检查通过后点击「继续部署」。
5. **执行部署**。点击「开始部署」，查看文件复制、配置写入和 VS Code 启动日志。逐项检查扩展安装结果，单个扩展失败时程序仍可能显示部署完成。

> [!WARNING]
> 重新部署会先删除目标目录下已有的 `Finance Recon Agent` 同名子目录，再复制模板。请先备份其中的账表、报告和自定义文件，或选择新的父目录。
>
> 部署会修改 VS Code 用户设置和工作区设置。Launcher 配置及工作区的 `.vscode/settings.json` 可能包含明文 API Key。分发时请使用原始模板，避免把已部署的工作区、配置备份或个人密钥一起发给同事。

![部署执行页，包含三个步骤、进度条和日志区域，截图为开始部署前的状态](docs/screenshots/deploy.png)

## 财务对账工作流

[Finance Recon Agent](Agents/Finance%20Recon%20Agent/README.md) 将财务人员的操作规则与可执行的 Python 工具放在同一个工作区中。例如，收到一季度的多份 Excel 表格后，使用者可以先要求助手导入数据，再提出「核对 Q1」，根据差异明细检查原表，确认后再进行修正和报告生成。

| 工作区内容 | 作用 |
| --- | --- |
| [Agent 定义](Agents/Finance%20Recon%20Agent/.github/agents/finance-recon-agent.agent.md) | 描述助手职责、操作约束和任务顺序 |
| [Skills](Agents/Finance%20Recon%20Agent/.github/skills/) | 组织环境初始化、表格结构化、数据核对、修正填充、脱敏、报告生成和 VS Code 工具使用规则 |
| [工具脚本](Agents/Finance%20Recon%20Agent/工具脚本/) | 执行 Excel 读取、字段映射、备份和修正等具体操作 |

工作台首页会扫描 `Agents/` 并展示模板介绍。当前部署程序固定复制 `Finance Recon Agent`。团队可以替换模板内的业务规则和脚本。如果需要部署其他名称的模板，还需调整 [路径配置](core/paths.py) 和 [部署逻辑](core/deploy_worker.py)。

## 部署流程

```mermaid
flowchart LR
    A[本地 Agent 模板] --> B[复制到目标工作区]
    C[模型地址与密钥] --> D[写入 VS Code 配置]
    B --> D
    D --> E[打开工作区]
    E --> F[按 ID 安装预设扩展]
    E --> G[VS Code Chat]
    G --> H[可访问的模型服务]
```

[部署程序](core/deploy_worker.py) 预设中文语言包、DeepSeek for Copilot、Draw.io 和 Office Viewer。找不到 `code` 命令时，可手动打开生成的工作区并检查扩展。[配置模块](core/vscode_manager.py) 负责备份和更新用户配置，包括模型选择、界面语言及扩展自动更新设置。

## 源码运行与打包

Windows 10/11，Python 3.11+。桌面界面使用 PySide6，PDF 预览使用 PyMuPDF，安装包由 PyInstaller 构建。

在项目根目录打开 PowerShell，运行以下命令启动工作台。源码版同样需要邀请码。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### 构建 Windows 安装包

Git 仓库不包含第三方安装介质。要随包分发环境安装程序，请按 [core/paths.py](core/paths.py) 中的文件名准备资源。

```text
Installers/
├── VSCodeUserSetup-x64-1.129.1.exe
└── python-manager-26.3 (1).msix
```

先构建应用目录，再生成单文件安装程序。构建脚本会清理原有的 `build/` 和 `dist/`，请提前保存需要保留的产物。

```powershell
.\.venv\Scripts\python.exe build.py
.\.venv\Scripts\python.exe installer\build_installer.py
```

| 构建产物 | 用途 |
| --- | --- |
| `dist/FinanceReconAgentLauncher/` | 可独立运行的应用目录 |
| `dist/AgentLauncher_Setup.exe` | 面向最终用户分发的 Windows 安装程序 |

## 许可证

MIT License
