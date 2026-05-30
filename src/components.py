"""Reusable Streamlit render components for the VALORANT Lineup Database."""

from typing import Callable

import streamlit as st

from config import VALORANT_CYAN, VALORANT_RED
from src.models import Lineup
from src.utils import is_video_url, resolve_media_path


# ──────────────────────────────────────────────
#  Lineup Card
# ──────────────────────────────────────────────


def render_lineup_card(
    lineup: Lineup,
    col: st.delta_generator.DeltaGenerator,
    *,
    on_edit: Callable[[str], None],
    on_delete: Callable[[str], None],
    on_favorite: Callable[[str], None],
    on_copy: Callable[[str], None],
) -> None:
    """Render a single lineup as a styled card inside *col*."""
    with col:
        # --- Card wrapper ---
        fav_class = "favorite" if lineup.favorite else ""
        st.markdown(
            f'<div class="lineup-card {fav_class}">',
            unsafe_allow_html=True,
        )

        # --- Agent + Skill badge ---
        skill_text = f" | 🌀 {lineup.skill_type}" if lineup.skill_type else ""
        st.markdown(
            f'<span style="color: {VALORANT_CYAN}; font-size: 0.8rem;">'
            f"🎯 {lineup.agent}{skill_text}</span>",
            unsafe_allow_html=True,
        )

        # --- Title row ---
        fav_star = "⭐" if lineup.favorite else ""
        st.markdown(
            f'<span class="card-title">{lineup.name}</span>'
            f'<span class="card-fav-star">{fav_star}</span>',
            unsafe_allow_html=True,
        )

        # --- Description ---
        with st.expander("📝 战术说明"):
            st.write(lineup.description)

        # --- Media preview ---
        render_media_preview(lineup.media_url)

        # --- Action buttons ---
        st.markdown("---")
        btn_cols = st.columns([1, 1, 1, 1, 1])
        with btn_cols[0]:
            if st.button("✏️", key=f"edit_{lineup.id}", help="编辑点位", use_container_width=True):
                on_edit(lineup.id)
        with btn_cols[1]:
            if st.button("🗑️", key=f"del_{lineup.id}", help="删除点位", use_container_width=True):
                on_delete(lineup.id)
        with btn_cols[2]:
            fav_icon = "⭐" if lineup.favorite else "☆"
            if st.button(fav_icon, key=f"fav_{lineup.id}", help="切换收藏", use_container_width=True):
                on_favorite(lineup.id)
        with btn_cols[3]:
            if st.button("📋", key=f"copy_{lineup.id}", help="复制到剪贴板", use_container_width=True):
                on_copy(lineup.id)
        with btn_cols[4]:
            st.caption(lineup.created_at[:10])

        # --- Close card wrapper ---
        st.markdown("</div>", unsafe_allow_html=True)


# ──────────────────────────────────────────────
#  Media Preview
# ──────────────────────────────────────────────

def render_media_preview(media_url: str) -> None:
    """Render an image or video preview with graceful error handling."""
    resolved = resolve_media_path(media_url)

    try:
        if is_video_url(resolved):
            st.video(resolved)
        else:
            st.image(resolved, use_container_width=True)
    except Exception:
        with st.expander("📷 媒体预览 (点击展开)", expanded=False):
            st.warning("⚠️ 无法加载媒体，请检查路径或链接地址。")
            st.caption(f"🔗 `{media_url}`")


# ──────────────────────────────────────────────
#  Empty State
# ──────────────────────────────────────────────

def render_empty_state(
    title: str = "🎯 VALORANT 战术点位库",
    subtitle: str = "左侧选择地图浏览，或在管理员菜单中添加您的第一个战术点位！",
) -> None:
    """Show a centered placeholder when no lineups match the current view."""
    st.markdown(
        f"""
        <div class="empty-state">
            <h2>{title}</h2>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────
#  Copy text display
# ──────────────────────────────────────────────

def render_copy_block(lineup: Lineup, map_name: str) -> None:
    """Display a formatted text block with Streamlit's built-in copy button."""
    from src.utils import lineup_to_clipboard_text

    text = lineup_to_clipboard_text(lineup, map_name)
    st.code(text, language="text")
