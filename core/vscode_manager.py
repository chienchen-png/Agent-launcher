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
}


def user_settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise RuntimeError("未检测到 APPDATA 环境变量。")
    return Path(appdata) / "Code" / "User" / "settings.json"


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


def write_finance_settings(base_url: str, api_key: str, model: str) -> Path | None:
    settings_path = user_settings_path()
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    current, indent = load_json(settings_path)

    backup_path: Path | None = None
    if settings_path.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = settings_path.with_name(f"settings.json.bak.{timestamp}")
        shutil.copy2(settings_path, backup_path)

    finance_config = {
        "finance-agent.config": {
            "base_url": base_url,
            "api_key": api_key,
            "model": model,
        }
    }
    merged = deep_merge_keep_existing(current, finance_config)
    for key, value in MANAGED_TOP_LEVEL.items():
        merged[key] = value
    merged["finance-agent.config"] = finance_config["finance-agent.config"]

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
