from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any


MANAGED_TOP_LEVEL = {
    "locale": "zh-cn",
    "workbench.startupEditor": "none",
    "extensions.autoCheckUpdates": False,
    "extensions.autoUpdate": False,
    "github.copilot.enable": {
        "*": True,
    },
    "github.copilot.chat.localeOverride": "zh-cn",
    # BYOK 模式下工具任务（title 生成、commit message 等）使用主模型，不回退到 Copilot
    "chat.byokUtilityModelDefault": "mainAgent",
    # 匿名访问模式：绕过 Copilot 登录限制，允许已登出用户通过 BYOK 使用聊天面板
    "chat.allowAnonymousAccess": True,
}

# 模型标识符格式: customendpoint/{provider_name}/{model_id}
# 由 write_chat_language_models() 写入 chatLanguageModels.json 后生效
MODEL_VENDOR = "customendpoint"


def user_data_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise RuntimeError("未检测到 APPDATA 环境变量。")
    return Path(appdata) / "Code" / "User"


def user_settings_path() -> Path:
    return user_data_dir() / "settings.json"


def chat_language_models_path() -> Path:
    """VS Code BYOK 模型配置文件路径。"""
    return user_data_dir() / "chatLanguageModels.json"


def make_model_identifier(provider_name: str, model_id: str) -> str:
    """构建 BYOK 模型完整标识符: customendpoint/ProviderName/model-id"""
    return f"{MODEL_VENDOR}/{provider_name}/{model_id}"


def detect_indent(text: str) -> int | str:
    for line in text.splitlines():
        stripped = line.lstrip(" \t")
        if stripped and stripped != line:
            prefix = line[: len(line) - len(stripped)]
            if "\t" in prefix:
                return "\t"
            return len(prefix)
    return 4


def load_json(path: Path) -> tuple[dict[str, Any], int | str]:
    if not path.exists():
        return {}, 4
    text = path.read_text(encoding="utf-8-sig")
    try:
        return json.loads(text), detect_indent(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"VS Code settings.json 格式有误，请先修复 JSON: {exc.msg}") from exc


def deep_merge_keep_existing(current: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    result = dict(current)
    for key, value in incoming.items():
        if key not in result:
            result[key] = value
        elif isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_keep_existing(result[key], value)
    return result


def write_finance_settings(
    base_url: str,
    api_key: str,
    model: str,
    model_identifier: str | None = None,
) -> Path | None:
    """将财务智能体相关配置写入 VS Code 全局 settings.json。

    Args:
        base_url: API 端点 URL（如 https://api.deepseek.com）
        api_key: API 密钥
        model: 模型 ID（如 deepseek-v4-pro）
        model_identifier: 完整的模型标识符（如 customendpoint/DEEPSEEK/deepseek-v4-pro）。
                          如果为空则不设置 chat.utilityModel。

    Returns:
        备份文件路径，如果没有备份则返回 None。
    """
    settings_path = user_settings_path()
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    current, indent = load_json(settings_path)

    backup_path: Path | None = None
    if settings_path.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = settings_path.with_name(f"settings.json.bak.{timestamp}")
        shutil.copy2(settings_path, backup_path)

    # 不再将 API key 明文写入 settings.json
    # API key 通过 chatLanguageModels.json → VS Code SecretStorage 管理
    merged = dict(current)

    # 清理旧格式 chat.customModelProviders（与 chatLanguageModels.json 冲突）
    merged.pop("chat.customModelProviders", None)

    for key, value in MANAGED_TOP_LEVEL.items():
        merged[key] = value

    # 设置聊天默认模型、Agent 模式默认模型、以及工具模型（title 生成等）
    if model_identifier:
        merged["chat.defaultModel"] = model_identifier
        merged["chat.defaultAgentModel"] = model_identifier
        merged["chat.utilityModel"] = model_identifier
        merged["chat.utilitySmallModel"] = model_identifier

    tmp_path = settings_path.with_suffix(".json.tmp")
    try:
        tmp_path.write_text(json.dumps(merged, ensure_ascii=False, indent=indent), encoding="utf-8")
        os.replace(tmp_path, settings_path)
        return backup_path
    except Exception:
        if backup_path and backup_path.exists():
            shutil.copy2(backup_path, settings_path)
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


# 只能出现在 model 级别（不能出现在 provider 级别）的字段。
# ⚠ url 虽然对 customendpoint 在 provider 级别语法合法，但会触发模型自动发现
#   （HTTP GET {url}/models），DeepSeek 等非 OpenAI API 返回的数据格式
#   会导致 Copilot 扩展初始化时崩溃（TypeError: e is not iterable），
#   因此 url 必须只在 model 级别填写，provider 级别绝对不能有。
_MODEL_ONLY_FIELDS = {"url", "toolCalling", "vision", "maxInputTokens", "maxOutputTokens",
                       "editTools", "thinking", "streaming", "requestHeaders", "modelOptions",
                       "supportsReasoningEffort", "reasoningEffortFormat", "zeroDataRetentionEnabled"}


def write_chat_language_models(
    provider_name: str,
    base_url: str,
    api_key: str,
    model_id: str,
    model_display_name: str | None = None,
    tool_calling: bool = True,
    vision: bool = False,
    max_input_tokens: int = 128000,
    max_output_tokens: int = 16000,
) -> str:
    """写入 VS Code BYOK 模型配置文件 chatLanguageModels.json。

    该文件被 VS Code Copilot 扩展读取，用于注册 Custom Endpoint 模型。
    VS Code 会在首次读取时将 API key 迁移到 SecretStorage。

    Args:
        provider_name: 提供者显示名称（如 "DEEPSEEK"）
        base_url: API 端点基础 URL（如 https://api.deepseek.com）
        api_key: API 密钥（明文，VS Code 会自动将其迁移到安全存储）
        model_id: 模型 ID（如 deepseek-v4-pro）
        model_display_name: 模型显示名称，默认与 model_id 相同
        tool_calling: 是否支持工具调用
        vision: 是否支持图像输入
        max_input_tokens: 最大输入 token 数
        max_output_tokens: 最大输出 token 数

    Returns:
        完整的模型标识符（如 "customendpoint/DEEPSEEK/deepseek-v4-pro"）
    """
    config_path = chat_language_models_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)

    # ── 备份原文件 ──
    backup_path: Path | None = None
    if config_path.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = config_path.with_name(f"chatLanguageModels.json.bak.{timestamp}")
        shutil.copy2(config_path, backup_path)

    # ── 读取现有配置 ──
    existing: list[dict[str, Any]] = []
    if config_path.exists():
        try:
            existing = json.loads(config_path.read_text(encoding="utf-8-sig"))
            if not isinstance(existing, list):
                existing = []
        except json.JSONDecodeError:
            existing = []

    # ── 构建新 model config ──
    model_config: dict[str, Any] = {
        "id": model_id,
        "name": model_display_name or model_id,
        "url": base_url.rstrip("/"),
        "toolCalling": tool_calling,
        "vision": vision,
        "maxInputTokens": max_input_tokens,
        "maxOutputTokens": max_output_tokens,
    }

    # ── 构建 provider config ──
    # ⚠ 绝对不能加 url 到 provider 级别！它会触发模型自动发现
    #   （HTTP GET {url}/models），导致 Copilot 扩展初始化崩溃。
    #   url 只在 model 级别填写。
    provider_config: dict[str, Any] = {
        "name": provider_name,
        "vendor": MODEL_VENDOR,
        "apiKey": api_key,
        "apiType": "chat-completions",
        "models": [model_config],
    }

    # ── 更新或添加 provider ──
    updated = False
    for i, entry in enumerate(existing):
        if isinstance(entry, dict) and entry.get("name") == provider_name:
            # 只清理此目标 provider 的 model-only 字段（不误伤其他 provider）
            for field in _MODEL_ONLY_FIELDS:
                entry.pop(field, None)
            # 保留该 provider 中与新模型 ID 不同的其他模型
            existing_models = entry.get("models", [])
            if isinstance(existing_models, list):
                other_models = [m for m in existing_models if isinstance(m, dict) and m.get("id") != model_id]
            else:
                other_models = []
            # 保留该 provider 中非 models 的字段（如 apiKey、apiType、url、settings 等）
            preserved = {k: v for k, v in entry.items() if k != "models"}
            merged_config = {**preserved, **provider_config}
            merged_config["models"] = other_models + [model_config]
            existing[i] = merged_config
            updated = True
            break

    if not updated:
        existing.append(provider_config)

    # ── 原子写入 ──
    tmp_path = config_path.with_suffix(".json.tmp")
    try:
        tmp_path.write_text(
            json.dumps(existing, ensure_ascii=False, indent="\t"),
            encoding="utf-8",
        )
        os.replace(tmp_path, config_path)
    except Exception:
        if backup_path and backup_path.exists():
            shutil.copy2(backup_path, config_path)
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return make_model_identifier(provider_name, model_id)
