"""Utility functions for the Sova Lineup Database."""

import json
from pathlib import Path
from typing import Optional

from config import MEDIA_DIR, PROJECT_ROOT, VIDEO_EXTENSIONS
from src.models import Lineup


# ──────────────────────────────────────────────
#  Media path resolution
# ──────────────────────────────────────────────

def resolve_media_path(url: str) -> str:
    """Convert a stored media reference into a usable file path or URL.

    Resolution order:
    1. HTTP(S) URLs — returned as-is.
    2. Absolute paths — try to find the file in ``media/`` by filename;
       if not found, return the original path as a fallback.
    3. Relative paths — resolve relative to ``PROJECT_ROOT``.
    """
    if url.startswith(("http://", "https://")):
        return url

    path = Path(url)

    if path.is_absolute():
        # Attempt to locate under media/ using the filename
        rel = MEDIA_DIR / path.name
        if rel.exists():
            return str(rel)
        # Check if the original absolute path still exists
        if path.exists():
            return str(path)
        return url  # fallback: keep original (may fail at render time)

    # Relative path — resolve against project root
    resolved = PROJECT_ROOT / path
    if resolved.exists():
        return str(resolved)
    return url


def is_video_url(url: str) -> bool:
    """Return True if *url* points to a video file based on extension."""
    return url.lower().endswith(VIDEO_EXTENSIONS)


# ──────────────────────────────────────────────
#  Clipboard / sharing
# ──────────────────────────────────────────────

def lineup_to_clipboard_text(lineup: Lineup, map_name: str = "") -> str:
    """Format a Lineup as a human-readable text block for sharing / copying."""
    parts = [
        f"【{lineup.name}】",
    ]
    if lineup.agent:
        parts.append(f"英雄: {lineup.agent}")
    if map_name:
        parts.append(f"地图: {map_name}")
    if lineup.skill_type:
        parts.append(f"技能: {lineup.skill_type}")
    parts.extend([
        f"说明: {lineup.description}",
        f"参考: {lineup.media_url}",
    ])
    return "\n".join(parts)


# ──────────────────────────────────────────────
#  Export / Import
# ──────────────────────────────────────────────

def generate_export_json(lineups: list[Lineup], map_name: str) -> str:
    """Serialize a list of lineups to a JSON string for export."""
    export = {map_name: [lineup.model_dump() for lineup in lineups]}
    return json.dumps(export, ensure_ascii=False, indent=2)


def generate_full_export(maps: dict[str, list[Lineup]]) -> str:
    """Serialize the full data set to a JSON string for export."""
    export = {name: [l.model_dump() for l in lineups] for name, lineups in maps.items()}
    return json.dumps(export, ensure_ascii=False, indent=2)


def import_lineups_from_json(
    json_str: str, target_map: str
) -> tuple[list[Lineup], list[str]]:
    """Parse and validate an import JSON string.

    Accepts both v1 (bare dict) and v2 (``MapData``) formats.
    Returns ``(imported_lineups, error_messages)``.
    """
    from src.models import LineupCreate, migrate_v1_to_v2

    errors: list[str] = []
    imported: list[Lineup] = []

    # --- 1. Parse JSON ---
    try:
        raw = json.loads(json_str)
    except json.JSONDecodeError as e:
        return [], [f"JSON 解析失败: {e}"]

    if not isinstance(raw, dict):
        return [], ["JSON 格式错误: 需要字典/对象格式"]

    # --- 2. Detect format and normalize ---
    # v2 MapData format — has "maps" and "version" keys
    if "maps" in raw and "version" in raw:
        map_dict = raw["maps"]
    elif "maps" in raw:
        map_dict = raw["maps"]
    else:
        # v1 flat format: {"MapName": [...]}
        map_dict = raw

    if not isinstance(map_dict, dict):
        return [], ["无法识别的数据格式: maps 不是字典"]

    # --- 3. Import from all maps in the file ---
    for src_map, items in map_dict.items():
        # Use specified map if provided, otherwise use original map name
        dest_map = target_map if target_map else src_map

        if not isinstance(items, list):
            errors.append(f"地图 '{src_map}' 的数据不是数组，已跳过")
            continue

        for item in items:
            if not isinstance(item, dict):
                errors.append(f"地图 '{src_map}' 中存在无效条目，已跳过")
                continue
            try:
                lineup = LineupCreate(**item)
                # Convert to full Lineup (auto-generates id, timestamps)
                full = Lineup(**lineup.model_dump())
                imported.append(full)
            except Exception as e:
                name = item.get("name", "未知")
                errors.append(f"验证失败 '{name}': {e}")

    return imported, errors
