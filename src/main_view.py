"""Main content area — filtered lineup display with card grid / tab toggle."""

import streamlit as st

from config import DEFAULT_AGENT
from src.components import (
    render_empty_state,
    render_lineup_card,
)
from src.edit_dialog import show_copy_dialog, show_delete_confirm, show_edit_dialog
from src.models import Lineup
from src.storage import get_lineups_for_map, toggle_favorite


def render_main_view() -> None:
    """Render the main content area: title, filtered results, and view toggle."""
    # Dynamic title with current agent
    agent_name = st.session_state.get("selected_agent", "")
    if agent_name:
        st.title(f"🎯 {agent_name} 战术点位库")
    else:
        st.title("🎯 VALORANT 战术点位库")

    # --- Gather filter state ---
    map_name = st.session_state.get("selected_map", "")
    search_query = st.session_state.get("search_query", "").strip().lower()
    filter_agents = st.session_state.get("filter_agents", [])
    favorites_only = st.session_state.get("show_favorites_only", False)

    # --- Check for pending dialogs ---
    _check_dialog_triggers()

    # --- If no map selected, show empty state ---
    if not map_name:
        render_empty_state(
            subtitle="👈 左侧选择地图浏览，或在「添加新点位」中创建您的第一个战术点位！"
        )
        return

    # --- Load & filter ---
    all_lineups = get_lineups_for_map(map_name)

    # If a specific agent is selected (not "全部"), pre-filter by agent
    if agent_name:
        all_lineups = [l for l in all_lineups if l.agent == agent_name]

    filtered = _apply_filters(all_lineups, search_query, filter_agents, favorites_only)

    if not filtered:
        _render_no_results(map_name, search_query)
        return

    # --- Header with count ---
    st.markdown(f"### 📍 {map_name}  ({len(filtered)} 个点位)")

    # --- View mode toggle ---
    view_mode = st.radio(
        "视图模式",
        ["🎴 卡片视图", "📑 标签页视图"],
        horizontal=True,
        label_visibility="collapsed",
        key="view_mode",
    )

    if view_mode.startswith("📑"):
        _render_tab_view(filtered, map_name)
    else:
        _render_card_grid(filtered, map_name)


# ══════════════════════════════════════════════════════════════════
#  Filter logic
# ══════════════════════════════════════════════════════════════════

def _apply_filters(
    lineups: list[Lineup],
    search: str,
    agents: list[str],
    fav_only: bool,
) -> list[Lineup]:
    """Apply all active filters and return the filtered list."""
    result = lineups

    # Agent filter
    if agents:
        result = [l for l in result if l.agent in agents]

    # Full-text search (name + description)
    if search:
        result = [
            l
            for l in result
            if search in l.name.lower() or search in l.description.lower()
        ]

    # Favorites only
    if fav_only:
        result = [l for l in result if l.favorite]

    return result


# ══════════════════════════════════════════════════════════════════
#  View renderers
# ══════════════════════════════════════════════════════════════════

def _render_card_grid(lineups: list[Lineup], map_name: str) -> None:
    """Render lineups in a responsive 3-column card grid."""
    COLS = 3
    for i in range(0, len(lineups), COLS):
        cols = st.columns(COLS)
        for j, lineup in enumerate(lineups[i : i + COLS]):
            render_lineup_card(
                lineup,
                cols[j],
                on_edit=lambda lid: _set_dialog("edit", lid),
                on_delete=lambda lid: _set_dialog("delete", lid),
                on_favorite=lambda lid: _handle_favorite_toggle(lid),
                on_copy=lambda lid: _set_dialog("copy", lid),
            )


def _render_tab_view(lineups: list[Lineup], map_name: str) -> None:
    """Render lineups using Streamlit tabs."""
    lineup_names = [l.name for l in lineups]
    tabs = st.tabs(lineup_names)

    for idx, tab in enumerate(tabs):
        with tab:
            lineup = lineups[idx]

            # Agent + Skill info
            c1, c2 = st.columns(2)
            with c1:
                st.info(f"**🎯 英雄:** {lineup.agent}")
            with c2:
                st.info(f"**🌀 技能:** {lineup.skill_type or '—'}")

            # Description
            st.markdown("#### 📝 战术说明")
            st.write(lineup.description)

            # Media
            st.markdown("#### 📷 视角参考")
            from src.utils import is_video_url, resolve_media_path

            resolved = resolve_media_path(lineup.media_url)
            try:
                if is_video_url(resolved):
                    st.video(resolved)
                else:
                    st.image(resolved, use_container_width=True)
            except Exception as e:
                st.error(f"无法加载媒体，请检查链接是否正确。({e})")

            # Action buttons
            bc1, bc2, bc3, bc4 = st.columns(4)
            with bc1:
                if st.button("✏️ 编辑", key=f"tab_edit_{lineup.id}"):
                    _set_dialog("edit", lineup.id)
            with bc2:
                if st.button("🗑️ 删除", key=f"tab_del_{lineup.id}"):
                    _set_dialog("delete", lineup.id)
            with bc3:
                fav_text = "⭐ 取消收藏" if lineup.favorite else "☆ 收藏"
                if st.button(fav_text, key=f"tab_fav_{lineup.id}"):
                    _handle_favorite_toggle(lineup.id)
            with bc4:
                if st.button("📋 复制", key=f"tab_copy_{lineup.id}"):
                    _set_dialog("copy", lineup.id)


# ══════════════════════════════════════════════════════════════════
#  Dialog & callback dispatch
# ══════════════════════════════════════════════════════════════════

def _set_dialog(dialog_type: str, lineup_id: str) -> None:
    """Queue a dialog to be shown on the next rerun."""
    st.session_state[f"pending_{dialog_type}_id"] = lineup_id


def _check_dialog_triggers() -> None:
    """Check for queued dialog triggers and show the appropriate dialog."""
    from src.storage import get_lineup

    for d_type in ("edit", "delete", "copy"):
        key = f"pending_{d_type}_id"
        lid = st.session_state.pop(key, None)
        if lid is None:
            continue

        lineup = get_lineup(lid)
        if lineup is None:
            st.warning("该点位已被删除。")
            continue

        if d_type == "edit":
            show_edit_dialog(lineup)
        elif d_type == "delete":
            show_delete_confirm(lineup)
        elif d_type == "copy":
            show_copy_dialog(lineup)


def _handle_favorite_toggle(lineup_id: str) -> None:
    """Toggle the favorite flag and rerun."""
    updated = toggle_favorite(lineup_id)
    if updated:
        st.rerun()


def _render_no_results(map_name: str, search_query: str) -> None:
    """Show a friendly message when no lineups match the current filters."""
    if search_query:
        render_empty_state(
            title="🔍 未找到匹配点位",
            subtitle=f"在「{map_name}」中没有找到包含「{search_query}」的点位，试试调整搜索词或筛选条件。",
        )
    else:
        render_empty_state(
            title="📭 该地图暂无点位",
            subtitle=f"「{map_name}」还没有战术点位，点击左侧「添加新点位」来创建第一个！",
        )
