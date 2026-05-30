"""Pydantic v2 data models for the VALORANT Lineup Database.

Schema version 4 — simplified: agent + skill_type are free-text,
charge / bounce fields removed (users describe these in the description).
"""

from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field, ValidationError, field_validator


# ──────────────────────────────────────────────
#  Lineup Models
# ──────────────────────────────────────────────

class LineupBase(BaseModel):
    """Shared fields — relaxed constraints for stored data."""

    agent: str = Field(default="猎枭 (Sova)", max_length=50, description="英雄名称")
    name: str = Field(..., max_length=100, description="点位名称")
    skill_type: str = Field(default="", max_length=100, description="技能类型")
    description: str = Field(..., max_length=2000, description="详细说明")
    media_url: str = Field(..., min_length=1, description="图片/视频链接")

    @field_validator("media_url")
    @classmethod
    def normalize_path(cls, v: str) -> str:
        """Normalize Windows backslashes to forward slashes for portability."""
        return v.replace("\\", "/")


class LineupCreate(LineupBase):
    """Schema for creating a new lineup — strict input validation."""

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("点位名称至少需要 2 个字符")
        if len(v) > 100:
            raise ValueError("点位名称不能超过 100 个字符")
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("详细说明至少需要 5 个字符")
        if len(v) > 2000:
            raise ValueError("详细说明不能超过 2000 个字符")
        return v


class Lineup(LineupBase):
    """Full lineup document as persisted in the data store."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
    )
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
    )
    favorite: bool = Field(default=False)
    tags: list[str] = Field(default_factory=list)


# ──────────────────────────────────────────────
#  Top-Level Container
# ──────────────────────────────────────────────

class MapData(BaseModel):
    """Top-level data container persisted to data_storage.json."""

    maps: dict[str, list[Lineup]] = Field(default_factory=dict)
    version: int = Field(default=4)


# ──────────────────────────────────────────────
#  Migrations
# ──────────────────────────────────────────────

def migrate_v1_to_v2(raw: dict) -> MapData:
    """v1 (flat dict) → v2 (MapData with UUID/timestamps/favorites)."""
    from copy import deepcopy

    if "maps" in raw and "version" in raw:
        return MapData.model_validate(raw)

    raw = deepcopy(raw)
    now = datetime.now(timezone.utc).isoformat()

    for _map_name, lineups in raw.items():
        if not isinstance(lineups, list):
            continue
        for lineup in lineups:
            if not isinstance(lineup, dict):
                continue
            if "id" not in lineup:
                lineup["id"] = str(uuid4())
            if "created_at" not in lineup:
                lineup["created_at"] = now
            if "updated_at" not in lineup:
                lineup["updated_at"] = lineup.get("created_at", now)
            if "favorite" not in lineup:
                lineup["favorite"] = False
            if "tags" not in lineup:
                lineup["tags"] = []
            if "media_url" in lineup:
                lineup["media_url"] = lineup["media_url"].replace("\\", "/")

    return MapData(maps=raw, version=2)


def migrate_v2_to_v3(data: MapData) -> MapData:
    """v2 → v3: add agent field."""
    for _map_name, lineups in data.maps.items():
        for lineup in lineups:
            if not lineup.agent:
                lineup.agent = "猎枭 (Sova)"
            if not lineup.charge if hasattr(lineup, "charge") else False:
                pass
    return MapData(maps={
        name: [Lineup(**l.model_dump()) for l in lineups]
        for name, lineups in data.maps.items()
    }, version=3)


def migrate_v3_to_v4(data: MapData) -> MapData:
    """v3 → v4: remove charge and bounce fields."""
    for _map_name, lineups in data.maps.items():
        for lineup in lineups:
            # Clean up charge/bounce defaults from v3
            if hasattr(lineup, "charge") and lineup.charge in ("不适用 (N/A)", ""):
                pass  # will be dropped
            if hasattr(lineup, "bounce") and lineup.bounce in ("不适用 (N/A)", ""):
                pass

    # Rebuild lineups without charge/bounce
    cleaned: dict[str, list[Lineup]] = {}
    for map_name, lineups in data.maps.items():
        cleaned[map_name] = []
        for l in lineups:
            d = l.model_dump()
            d.pop("charge", None)
            d.pop("bounce", None)
            cleaned[map_name].append(Lineup(**d))

    return MapData(maps=cleaned, version=4)


# ──────────────────────────────────────────────
#  Validation error → Chinese
# ──────────────────────────────────────────────

def format_validation_error(exc: ValidationError) -> str:
    """Convert a Pydantic ValidationError into a Chinese error string."""
    messages: list[str] = []
    for error in exc.errors():
        loc = " → ".join(str(p) for p in error["loc"])
        msg = error.get("msg", "校验失败")

        if "String should have at least" in msg:
            msg = msg.replace("String should have at least", "字段至少需要")
            msg = msg.replace("characters", "个字符")
        elif "String should have at most" in msg:
            msg = msg.replace("String should have at most", "字段不能超过")
            msg = msg.replace("characters", "个字符")
        elif "Field required" in msg:
            msg = "此字段为必填项"
        elif "Value error" in msg:
            msg = msg.replace("Value error, ", "")

        loc_cn = loc.replace("name", "点位名称") \
                    .replace("description", "详细说明") \
                    .replace("agent", "英雄") \
                    .replace("skill_type", "技能类型") \
                    .replace("media_url", "媒体链接")

        messages.append(f"❌ {loc_cn}: {msg}")

    return "\n".join(messages) if messages else "❌ 数据校验失败，请检查输入。"
