"""Modal dialogs for editing and deleting lineups.

Requires Streamlit >= 1.38 for ``st.dialog`` support.
"""

import streamlit as st

from src.models import Lineup, LineupCreate, format_validation_error
from src.storage import delete_lineup, update_lineup, load_data


def _get_known_agents() -> list[str]:
    """Collect all agent names from existing data."""
    data = load_data()
    agents: set[str] = set()
    for lineups in data.maps.values():
        for l in lineups:
            if l.agent:
                agents.add(l.agent)
    if not agents:
        agents.add("猎枭 (Sova)")
    return sorted(agents)


def show_edit_dialog(lineup: Lineup) -> None:
    """Open a modal dialog pre-filled with *lineup* data for editing."""
    @st.dialog("✏️ 编辑点位", width="large")
    def _dialog():
        # Agent — free text input
        new_agent = st.text_input(
            "英雄",
            value=lineup.agent,
            placeholder="输入英雄名称",
            key="edit_agent",
        )

        new_name = st.text_input("点位名称", value=lineup.name, max_chars=100)

        # Skill type — free text
        new_skill = st.text_input(
            "技能类型",
            value=lineup.skill_type or "",
            placeholder="例: 侦察箭 (Recon Bolt)",
            key="edit_skill",
        )

        new_desc = st.text_area(
            "详细说明",
            value=lineup.description,
            max_chars=2000,
            height=150,
        )
        new_media = st.text_input("图片/视频链接", value=lineup.media_url)

        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            if st.button("💾 保存修改", use_container_width=True, type="primary"):
                if not new_name.strip():
                    st.error("点位名称不能为空")
                    return
                if not new_desc.strip():
                    st.error("详细说明不能为空")
                    return

                try:
                    from pydantic import ValidationError

                    LineupCreate(
                        agent=new_agent,
                        name=new_name.strip(),
                        skill_type=new_skill.strip(),
                        description=new_desc.strip(),
                        media_url=new_media.strip() or lineup.media_url,
                    )
                except ValidationError as e:
                    st.error(format_validation_error(e))
                    return

                updated = update_lineup(lineup.id, {
                    "agent": new_agent,
                    "name": new_name.strip(),
                    "skill_type": new_skill.strip(),
                    "description": new_desc.strip(),
                    "media_url": new_media.strip() or lineup.media_url,
                })
                if updated:
                    st.success("✅ 点位已更新！")
                    st.rerun()
                else:
                    st.error("更新失败，请重试。")
        with c2:
            if st.button("❌ 取消", use_container_width=True):
                st.rerun()

    _dialog()


def show_delete_confirm(lineup: Lineup) -> None:
    """Open a confirmation dialog before deleting a lineup."""

    @st.dialog("⚠️ 确认删除", width="small")
    def _dialog():
        st.warning(
            f"确定要删除点位 **「{lineup.name}」** 吗？\n\n"
            "此操作**不可撤销**，所有数据将永久丢失。"
        )

        c1, c2 = st.columns(2)
        with c1:
            if st.button("✅ 确认删除", use_container_width=True, type="primary"):
                success = delete_lineup(lineup.id)
                if success:
                    st.success("🗑️ 点位已删除！")
                    st.rerun()
                else:
                    st.error("删除失败，请重试。")
        with c2:
            if st.button("❌ 取消", use_container_width=True):
                st.rerun()

    _dialog()


def show_copy_dialog(lineup: Lineup) -> None:
    """Open a modal showing formatted text for copying."""

    @st.dialog("📋 复制点位信息", width="large")
    def _dialog():
        from src.utils import lineup_to_clipboard_text

        text = lineup_to_clipboard_text(lineup, "")
        st.code(text, language="text", line_numbers=False)
        st.caption("💡 选中上方文本后 Ctrl+C 复制，或使用代码块右上角的复制按钮。")

        if st.button("🔙 关闭", use_container_width=True):
            st.rerun()

    _dialog()


def _safe_index(options: list[str], value: str) -> int:
    """Return the index of *value* in *options*, defaulting to 0."""
    try:
        return options.index(value)
    except ValueError:
        return 0
