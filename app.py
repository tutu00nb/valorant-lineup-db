"""VALORANT Tactical Lineup Database — Entry point.

Launch with::

    streamlit run app.py
"""

import streamlit as st

from config import APP_ICON, APP_TITLE
from src.main_view import render_main_view
from src.sidebar import render_sidebar
from src.storage import initialize_data
from src.theme import inject_css


def main() -> None:
    """Configure the page, inject styles, initialize data, render UI."""
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon=APP_ICON,
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={
            "About": (
                f"{APP_ICON} {APP_TITLE}\n\n"
                "浏览、搜索和管理 VALORANT 全英雄战术技能点位。"
            )
        },
    )

    inject_css()
    initialize_data()
    render_sidebar()
    render_main_view()


if __name__ == "__main__":
    main()
