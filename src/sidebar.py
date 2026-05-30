"""Sidebar rendering — agent selector, map selector, search, filters, add form, import/export."""

import json
from pathlib import Path

import streamlit as st

from config import DEFAULT_AGENT, MEDIA_DIR
from src.models import LineupCreate, format_validation_error
from src.storage import add_lineup, get_all_maps, load_data
from src.utils import generate_full_export, import_lineups_from_json


def render_sidebar() -> None:
    """Render the complete sidebar with all sections."""
    st.sidebar.title("🎯 战术面板")

    # --- Section 1: Agent selector ---
    _render_agent_selector()

    # --- Section 2: Map selector ---
    _render_map_selector()

    # --- Section 3: Search ---
    _render_search()

    # --- Section 4: Filters ---
    _render_filters()

    # --- Section 5: Add lineup form ---
    st.sidebar.markdown("---")
    with st.sidebar.expander("➕ 添加新点位", expanded=False):
        _render_add_form()

    # --- Section 6: Import / Export ---
    st.sidebar.markdown("---")
    with st.sidebar.expander("📦 导入 / 导出", expanded=False):
        _render_import_export()


# ══════════════════════════════════════════════════════════════════
#  Sub-sections
# ══════════════════════════════════════════════════════════════════

def _get_known_agents() -> list[str]:
    """Collect all agent names from existing data for autocomplete."""
    data = load_data()
    agents: set[str] = set()
    for lineups in data.maps.values():
        for l in lineups:
            if l.agent:
                agents.add(l.agent)
    if DEFAULT_AGENT not in agents:
        agents.add(DEFAULT_AGENT)
    return sorted(agents)


def _render_agent_selector() -> None:
    """Agent selector — dropdown of known agents, filters the main view."""
    known = _get_known_agents()
    current = st.session_state.get("selected_agent", "")

    # Options: "全部英雄" + known agents
    options = ["🎯 全部英雄"] + known

    default_idx = options.index(current) if current in options else 0

    selected = st.sidebar.selectbox(
        "选择英雄",
        options,
        index=default_idx,
        key="agent_selector",
    )
    # Store the actual agent name (strip the "🎯 " prefix)
    if selected and selected.startswith("🎯 "):
        st.session_state.selected_agent = ""
    else:
        st.session_state.selected_agent = selected


def _render_map_selector() -> None:
    """Map dropdown selector."""
    maps = get_all_maps()
    current = st.session_state.get("selected_map", "")

    default_idx = 0
    if current in maps:
        default_idx = maps.index(current)

    selected = st.sidebar.selectbox(
        "选择地图",
        maps,
        index=default_idx if maps else 0,
        key="map_selector",
        placeholder="选择一个地图..." if maps else "暂无地图数据",
    )
    st.session_state.selected_map = selected if maps else ""


def _render_search() -> None:
    """Search text input."""
    st.sidebar.markdown("---")
    st.session_state.search_query = st.sidebar.text_input(
        "🔍 搜索点位",
        value=st.session_state.get("search_query", ""),
        placeholder="输入点位名称或描述关键词...",
    )


def _render_filters() -> None:
    """Collapsible filter section (minimal — search is the primary filter)."""
    with st.sidebar.expander("🎯 筛选条件", expanded=False):
        st.session_state.show_favorites_only = st.checkbox(
            "⭐ 仅显示收藏",
            value=st.session_state.get("show_favorites_only", False),
            key="fav_only_checkbox",
        )

        # Agent filter
        known = _get_known_agents()
        st.session_state.filter_agents = st.multiselect(
            "筛选英雄",
            known,
            default=st.session_state.get("filter_agents", []),
            key="filter_agents_widget",
        )


def _render_add_form() -> None:
    """Add lineup form with combo agent selector (dropdown + text input for new)."""
    selected_map = st.session_state.get("selected_map", "")
    selected_agent = st.session_state.get("selected_agent", "")
    known_agents = _get_known_agents()

    with st.form("add_lineup_form", clear_on_submit=True):
        st.markdown("##### 录入点位信息")

        # Agent — dropdown of known agents + option to add new
        agent_options = known_agents + ["+ ✍️ 添加新英雄..."]
        default_idx = agent_options.index(selected_agent) if selected_agent in agent_options else 0
        agent_select = st.selectbox(
            "英雄 *",
            agent_options,
            index=default_idx,
            key="add_agent_select",
        )

        # Text input for new agent (shown alongside, used when "+ 添加新英雄..." is selected)
        new_agent_name = st.text_input(
            "新英雄名称",
            value="",
            placeholder="仅当上方选择「添加新英雄」时需要填写",
            key="add_agent_new",
        )

        new_map = st.text_input(
            "地图名称 (输入新名称可创建新地图)",
            value=selected_map,
            key="add_map_name",
        )
        lineup_name = st.text_input(
            "点位名称 *",
            placeholder="例: B包点-B大侦察箭",
            key="add_name",
        )

        # Skill type — free text
        skill_type = st.text_input(
            "技能类型",
            placeholder="例: 侦察箭 (Recon Bolt), 炸药包 (Blast Pack)...",
            key="add_skill",
        )

        # Media: URL input
        media_url = st.text_input(
            "图片/视频链接 URL",
            placeholder="https://... 或本地路径如 media/shot.png",
            key="add_media_url",
        )

        # Media: file upload
        uploaded = st.file_uploader(
            "或上传本地文件",
            type=["png", "jpg", "jpeg", "gif", "mp4", "webm", "mov"],
            key="add_media_upload",
        )

        description = st.text_area(
            "详细说明 (站位与瞄点描述) *",
            placeholder="描述站位、瞄准点、蓄力、弹跳等具体操作...",
            max_chars=2000,
            key="add_desc",
        )

        # --- Submit ---
        submitted = st.form_submit_button("💾 保存点位")

        if submitted:
            errors = []

            # Resolve agent: use new name if "add new" was selected, otherwise use dropdown value
            if agent_select == "+ ✍️ 添加新英雄...":
                form_agent = new_agent_name.strip()
                if not form_agent:
                    errors.append("请在上方输入新英雄名称，或从下拉菜单中选择已有英雄")
            else:
                form_agent = agent_select

            if not new_map.strip():
                errors.append("地图名称不能为空")
            if not lineup_name.strip():
                errors.append("点位名称不能为空")
            if not description.strip():
                errors.append("详细说明不能为空")

            # Resolve media URL
            final_media_url = media_url.strip()

            if uploaded is not None:
                MEDIA_DIR.mkdir(exist_ok=True)
                file_path = MEDIA_DIR / uploaded.name
                try:
                    with open(file_path, "wb") as f:
                        f.write(uploaded.getbuffer())
                    final_media_url = str(file_path.relative_to(Path.cwd()))
                except Exception as e:
                    errors.append(f"文件保存失败: {e}")

            if not final_media_url:
                errors.append("请提供图片/视频链接或上传本地文件")

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                try:
                    created = LineupCreate(
                        agent=form_agent,
                        name=lineup_name.strip(),
                        skill_type=skill_type.strip(),
                        description=description.strip(),
                        media_url=final_media_url,
                    )
                    add_lineup(new_map.strip(), created)
                    st.success("✅ 点位添加成功！正在刷新...")
                    st.session_state.selected_agent = form_agent
                    st.rerun()
                except Exception as e:
                    from pydantic import ValidationError

                    if isinstance(e, ValidationError):
                        st.error(format_validation_error(e))
                    else:
                        st.error(f"❌ 数据校验失败: {e}")


def _render_import_export() -> None:
    """Export download button and import uploader."""
    st.markdown("##### 📤 导出数据")

    data = load_data()
    export_json = generate_full_export(data.maps)
    st.download_button(
        label="⬇️ 下载全部数据 (JSON)",
        data=export_json,
        file_name="sova_lineups_export.json",
        mime="application/json",
        use_container_width=True,
    )

    st.markdown("##### 📥 导入数据")
    import_file = st.file_uploader(
        "选择 JSON 文件导入",
        type=["json"],
        key="import_file",
        label_visibility="collapsed",
    )

    if import_file is not None:
        try:
            json_str = import_file.read().decode("utf-8")
        except UnicodeDecodeError:
            st.error("❌ 文件编码错误，请使用 UTF-8 编码的 JSON 文件。")
            return

        imported, errors = import_lineups_from_json(json_str, "")

        if errors:
            for e in errors:
                st.warning(f"⚠️ {e}")

        if imported:
            from src.storage import save_data

            data = load_data()
            raw = json.loads(json_str)
            if isinstance(raw, dict):
                if "maps" in raw and "version" in raw:
                    map_dict = raw["maps"]
                else:
                    map_dict = raw
                if isinstance(map_dict, dict):
                    for src_map, items in map_dict.items():
                        if not isinstance(items, list):
                            continue
                        if src_map not in data.maps:
                            data.maps[src_map] = []
                        for item in items:
                            if isinstance(item, dict):
                                try:
                                    # Strip fields that don't exist in current model
                                    item.pop("charge", None)
                                    item.pop("bounce", None)
                                    lc = LineupCreate(**item)
                                    from src.models import Lineup
                                    from datetime import datetime, timezone

                                    now = datetime.now(timezone.utc).isoformat()
                                    full = Lineup(
                                        **lc.model_dump(),
                                        created_at=now,
                                        updated_at=now,
                                    )
                                    data.maps[src_map].append(full)
                                except Exception:
                                    pass

            save_data(data)
            st.success(f"✅ 成功导入 {len(imported)} 个点位！")
            st.rerun()

        if not imported and not errors:
            st.info("未能从文件中识别出有效的点位数据。")
