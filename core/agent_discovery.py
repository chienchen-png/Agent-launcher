from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .paths import TEMPLATES_DIR


@dataclass
class AgentInfo:
    key: str
    name: str
    version: str
    description: str
    readme_text: str
    folder: Path


def discover_agents() -> list[AgentInfo]:
    agents: list[AgentInfo] = []
    if not TEMPLATES_DIR.exists():
        return agents
    for child in sorted(TEMPLATES_DIR.iterdir()):
        if not child.is_dir():
            continue
        readme = child / "README.md"
        if not readme.exists():
            continue
        text = readme.read_text(encoding="utf-8")
        name = _extract_title(text) or child.name
        version = _extract_version(text) or "—"
        description = _extract_description(text) or ""
        agents.append(AgentInfo(
            key=child.name,
            name=name,
            version=version,
            description=description,
            readme_text=text,
            folder=child,
        ))
    return agents


def _extract_title(text: str) -> str | None:
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    if not match:
        return None
    title = match.group(1).strip()
    # 优先取括号内的英文名作为显示名称，例如 "财务填充与校验智能体（Finance Recon Agent）" → "Finance Recon Agent"
    en = re.search(r"[（(]([^）)]+)[）)]", title)
    if en:
        return en.group(1).strip()
    return title.strip()


def _extract_version(text: str) -> str | None:
    match = re.search(r"\*\*版本\*\*[：:]\s*(.+?)\s*(?:\||\n|$)", text)
    if match:
        return match.group(1).strip()
    return None


def _extract_description(text: str) -> str | None:
    """从 README 中提取一段干净的纯文本简介。"""
    for line in text.splitlines():
        stripped = line.strip()
        # "概括" 引用行：去掉 markdown 标记
        if stripped.startswith(">") and "概括" in stripped:
            desc = stripped.lstrip("> ").strip()
            desc = re.sub(r"\*\*概括\*\*[：:]\s*", "", desc)
            return desc
    # 回退：取第一段足够长的非标题行
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or not stripped:
            continue
        if len(stripped) > 30:
            return stripped
    return None
