"""Data access layer — JSON persistence with Streamlit caching.

All file I/O lives here.  No other module reads or writes the data file directly.
"""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import streamlit as st

from config import DATA_FILE, DATA_VERSION
from src.models import (
    Lineup,
    LineupCreate,
    MapData,
    migrate_v1_to_v2,
    migrate_v2_to_v3,
    migrate_v3_to_v4,
)


# ══════════════════════════════════════════════════════════════════
#  Cache & Load
# ══════════════════════════════════════════════════════════════════

@st.cache_data(ttl=0)
def load_data() -> MapData:
    """Load data from the JSON file, migrating v1 → v2 automatically.

    Uses ``st.cache_data(ttl=0)`` — the cache lives until explicitly
    cleared by ``save_data()``, so the file is only read once per mutation.
    """
    # --- Read raw JSON ---
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        return MapData()
    except json.JSONDecodeError:
        st.warning("⚠️ 数据文件损坏，尝试从备份恢复...")
        backup = Path(str(DATA_FILE) + ".bak")
        if backup.exists():
            try:
                with open(backup, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                st.success("✅ 已从备份恢复数据")
            except Exception:
                return MapData()
        else:
            return MapData()

    # --- Detect schema version ---
    version = raw.get("version", 0)

    if version < DATA_VERSION:
        return _migrate_and_save(raw, version)

    # --- Validate current version ---
    try:
        return MapData.model_validate(raw)
    except Exception as e:
        st.warning(f"⚠️ 数据校验失败: {e}，尝试自动修复...")
        return MapData()


def _migrate_and_save(raw: dict, old_version: int) -> MapData:
    """Back up, migrate, and persist data from any old version."""
    # Back up the original file
    bak_path = Path(str(DATA_FILE) + ".bak")
    try:
        shutil.copy2(DATA_FILE, bak_path)
    except Exception:
        pass

    data: MapData

    if old_version == 0:
        # v0/v1 → v2 → v3 → v4
        data = migrate_v1_to_v2(raw)
        data = migrate_v2_to_v3(data)
        data = migrate_v3_to_v4(data)
    elif old_version == 2:
        # v2 → v3 → v4
        data_v2 = MapData.model_validate(raw)
        data = migrate_v2_to_v3(data_v2)
        data = migrate_v3_to_v4(data)
    elif old_version == 3:
        # v3 → v4 (remove charge/bounce)
        data_v3 = MapData.model_validate(raw)
        data = migrate_v3_to_v4(data_v3)
    else:
        data = MapData.model_validate(raw) if raw else MapData()

    # Persist the migrated result
    _write_atomic(data)
    st.success("📦 数据已自动升级到最新格式 (备份已保存为 .bak)")
    return data


# ══════════════════════════════════════════════════════════════════
#  Persistence
# ══════════════════════════════════════════════════════════════════

def save_data(data: MapData) -> None:
    """Persist MapData to disk and invalidate the load cache."""
    _write_atomic(data)
    load_data.clear()


def _write_atomic(data: MapData) -> None:
    """Atomic write: dump to temp file, then rename (avoids corruption on crash)."""
    tmp = Path(str(DATA_FILE) + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(
                data.model_dump(mode="json"),
                f,
                ensure_ascii=False,
                indent=2,
            )
        tmp.replace(DATA_FILE)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise


# ══════════════════════════════════════════════════════════════════
#  Initialization
# ══════════════════════════════════════════════════════════════════

def initialize_data() -> None:
    """Ensure the data file exists and create default demo lineups if empty."""
    if not DATA_FILE.exists():
        default = _default_data()
        _write_atomic(default)
        load_data.clear()


def _default_data() -> MapData:
    """Return a MapData populated with one demo lineup."""
    now = datetime.now(timezone.utc).isoformat()
    demo = Lineup(
        id="demo-001",
        created_at=now,
        updated_at=now,
        agent="猎枭 (Sova)",
        name="B包点防守 - 探B大侦察箭",
        skill_type="侦察箭 (Recon Bolt)",
        description=(
            "站在B包点靠墙箱子上方，紧贴角落。"
            "瞄准B大窗户左上角的云层与建筑交界处，"
            "使用两段蓄力和一次弹跳。"
            "该箭矢会落在B大门外墙上，扫描整个B大通道。"
        ),
        media_url=(
            "https://images.contentstack.io/v3/assets/"
            "bltb6530b271fddd0b1/bltc825c6589eda7717/"
            "5eb7cdc6ee88132a6f6cf725/"
            "V_AGENTS_5873x3286_Sova_CoreSkills_Recon.jpg"
        ),
    )
    return MapData(maps={"亚海悬城 (Ascent)": [demo]}, version=DATA_VERSION)


# ══════════════════════════════════════════════════════════════════
#  CRUD Operations
# ══════════════════════════════════════════════════════════════════

def get_all_maps() -> list[str]:
    """Return a sorted list of all map names."""
    data = load_data()
    return sorted(data.maps.keys())


def get_lineups_for_map(map_name: str) -> list[Lineup]:
    """Return all lineups for a given map (empty list if map missing)."""
    data = load_data()
    return data.maps.get(map_name, [])


def get_lineup(lineup_id: str) -> Optional[Lineup]:
    """Find a single lineup by its UUID."""
    data = load_data()
    for lineups in data.maps.values():
        for lineup in lineups:
            if lineup.id == lineup_id:
                return lineup
    return None


def add_lineup(map_name: str, lineup_create: LineupCreate) -> Lineup:
    """Create a new lineup and persist.  Returns the full Lineup."""
    data = load_data()
    now = datetime.now(timezone.utc).isoformat()
    full = Lineup(
        **lineup_create.model_dump(),
        created_at=now,
        updated_at=now,
    )
    if map_name not in data.maps:
        data.maps[map_name] = []
    data.maps[map_name].append(full)
    save_data(data)
    return full


def update_lineup(lineup_id: str, updates: dict) -> Optional[Lineup]:
    """Update an existing lineup's fields. Returns the updated Lineup or None."""
    data = load_data()
    for map_name, lineups in data.maps.items():
        for i, lineup in enumerate(lineups):
            if lineup.id == lineup_id:
                current = lineup.model_dump()
                current.update(updates)
                current["updated_at"] = datetime.now(timezone.utc).isoformat()
                current.pop("id", None)  # Protect ID from mutation
                updated = Lineup(id=lineup_id, **{k: v for k, v in current.items() if k in Lineup.model_fields})
                # Rebuild properly
                updated = Lineup(
                    id=lineup_id,
                    name=current.get("name", lineup.name),
                    skill_type=current.get("skill_type", lineup.skill_type),
                    charge=current.get("charge", lineup.charge),
                    bounce=current.get("bounce", lineup.bounce),
                    description=current.get("description", lineup.description),
                    media_url=current.get("media_url", lineup.media_url),
                    created_at=current.get("created_at", lineup.created_at),
                    updated_at=current["updated_at"],
                    favorite=current.get("favorite", lineup.favorite),
                    tags=current.get("tags", lineup.tags),
                )
                data.maps[map_name][i] = updated
                save_data(data)
                return updated
    return None


def delete_lineup(lineup_id: str) -> bool:
    """Delete a lineup by ID. Returns True if found and deleted."""
    data = load_data()
    for map_name, lineups in list(data.maps.items()):
        for i, lineup in enumerate(lineups):
            if lineup.id == lineup_id:
                del data.maps[map_name][i]
                # Clean up empty maps
                if not data.maps[map_name]:
                    del data.maps[map_name]
                save_data(data)
                return True
    return False


def toggle_favorite(lineup_id: str) -> Optional[Lineup]:
    """Toggle the favorite flag on a lineup. Returns updated Lineup or None."""
    data = load_data()
    for map_name, lineups in data.maps.items():
        for i, lineup in enumerate(lineups):
            if lineup.id == lineup_id:
                updated = lineup.model_copy(update={
                    "favorite": not lineup.favorite,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                })
                data.maps[map_name][i] = updated
                save_data(data)
                return updated
    return None


def reorder_lineups(map_name: str, lineup_ids: list[str]) -> bool:
    """Reorder lineups in a map to match the given ID sequence."""
    data = load_data()
    if map_name not in data.maps:
        return False
    id_to_lineup = {l.id: l for l in data.maps[map_name]}
    if set(lineup_ids) != set(id_to_lineup.keys()):
        return False
    data.maps[map_name] = [id_to_lineup[lid] for lid in lineup_ids]
    save_data(data)
    return True
