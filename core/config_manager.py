from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from .paths import CONFIG_DIR, CONFIG_FILE

DEFAULT_CONFIG: dict[str, Any] = {
    "$schema": "Agent Launcher V1.0 Config",
    "version": "1.0",
    "last_agent": "Finance Recon Agent",
    "api": {
        "base_url": "https://api.deepseek.com",
        "api_key": "",
        "model": "deepseek-v4-pro",
        "verified": False,
    },
    "target_folder": "",
    "ui": {
        "enable_animations": True,
        "enable_button_shine": True,
        "animation_speed": "normal",
    },
    "last_modified": "",
}


def _deep_merge(defaults: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(defaults)
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


class ConfigManager:
    def __init__(self, path: Path = CONFIG_FILE) -> None:
        self.path = path
        self.data = self.load()

    def load(self) -> dict[str, Any]:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            data = deepcopy(DEFAULT_CONFIG)
            data["last_modified"] = datetime.now().isoformat(timespec="seconds")
            self._write(data)
            return data
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            raw = {}
        data = _deep_merge(DEFAULT_CONFIG, raw)
        self.data = data
        return data

    def save(self) -> None:
        self.data["last_modified"] = datetime.now().isoformat(timespec="seconds")
        self._write(self.data)

    def _write(self, data: dict[str, Any]) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")
        tmp_path.replace(self.path)

    @property
    def api(self) -> dict[str, str]:
        return self.data.setdefault("api", {})

    @property
    def target_folder(self) -> str:
        return str(self.data.get("target_folder", ""))

    @target_folder.setter
    def target_folder(self, value: str) -> None:
        self.data["target_folder"] = value

    def update_api(self, base_url: str, api_key: str, model: str) -> None:
        self.data["api"] = {
            "base_url": base_url.strip(),
            "api_key": api_key.strip(),
            "model": model.strip() or "deepseek-v4-pro",
        }
        self.save()

    def mark_api_verified(self) -> None:
        """标记 API 已通过连通性测试。"""
        self.api["verified"] = True
        self.save()

    def reset_config(self) -> None:
        """清空用户写入的 API 密钥和目标文件夹，回到初始状态。"""
        self.data["api"] = deepcopy(DEFAULT_CONFIG["api"])
        self.data["target_folder"] = ""
        self.save()

    def animations_enabled(self) -> bool:
        ui = self.data.get("ui", {})
        return bool(ui.get("enable_animations", True)) and ui.get("animation_speed") != "off"

    def button_shine_enabled(self) -> bool:
        ui = self.data.get("ui", {})
        return self.animations_enabled() and bool(ui.get("enable_button_shine", True))

    def animation_factor(self) -> float:
        speed = self.data.get("ui", {}).get("animation_speed", "normal")
        return {"fast": 0.7, "normal": 1.0, "slow": 1.3, "off": 0.0}.get(speed, 1.0)
