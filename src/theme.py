"""CSS injection and theme constants for the Sova Lineup Database.

All visual styling is centralized here — no other module writes raw CSS.
"""

import streamlit as st

from config import (
    VALORANT_BORDER,
    VALORANT_CARD_BG,
    VALORANT_CARD_HOVER_BORDER,
    VALORANT_CYAN,
    VALORANT_DARK_BG,
    VALORANT_FAVORITE_BORDER,
    VALORANT_GOLD,
    VALORANT_RED,
    VALORANT_SIDEBAR_BG,
    VALORANT_TEXT,
    VALORANT_YELLOW,
)


def inject_css() -> None:
    """Inject all custom CSS: base theme, cards, animations, dialogs, scrollbar."""
    st.markdown(
        f"""
        <style>
            /* ==========================================
               Base Theme — VALORANT Dark
               ========================================== */
            .stApp {{
                background-color: {VALORANT_DARK_BG};
                color: {VALORANT_TEXT};
            }}

            section[data-testid="stSidebar"] {{
                background-color: {VALORANT_SIDEBAR_BG};
                border-right: 1px solid {VALORANT_BORDER};
            }}

            /* Headings */
            h1, h2, h3 {{
                color: {VALORANT_RED} !important;
                font-family: 'Impact', 'Arial Black', sans-serif;
                text-transform: uppercase;
                letter-spacing: 1px;
            }}

            h4, h5, h6 {{
                color: {VALORANT_CYAN} !important;
            }}

            /* Buttons */
            button[data-testid="baseButton-secondaryFormSubmit"] {{
                background-color: {VALORANT_RED} !important;
                color: #ffffff !important;
                border: 2px solid {VALORANT_RED} !important;
                border-radius: 4px;
                font-weight: bold;
                transition: 0.3s;
            }}
            button[data-testid="baseButton-secondaryFormSubmit"]:hover {{
                background-color: transparent !important;
                color: {VALORANT_RED} !important;
            }}

            /* Custom alert boxes */
            div[data-testid="stInfo"] {{
                background-color: rgba(0, 255, 204, 0.1) !important;
                border-left: 4px solid {VALORANT_CYAN} !important;
                color: {VALORANT_TEXT};
            }}
            div[data-testid="stWarning"] {{
                background-color: rgba(255, 255, 0, 0.1) !important;
                border-left: 4px solid {VALORANT_YELLOW} !important;
                color: {VALORANT_TEXT};
            }}
            div[data-testid="stError"] {{
                background-color: rgba(255, 70, 85, 0.1) !important;
                border-left: 4px solid {VALORANT_RED} !important;
                color: {VALORANT_TEXT};
            }}

            /* ==========================================
               Card Styles
               ========================================== */
            .lineup-card {{
                background: {VALORANT_CARD_BG};
                border: 1px solid {VALORANT_BORDER};
                border-radius: 8px;
                padding: 16px 20px;
                margin-bottom: 16px;
                transition: all 0.25s ease;
                position: relative;
                overflow: hidden;
            }}

            .lineup-card:hover {{
                border-color: {VALORANT_CARD_HOVER_BORDER};
                transform: translateY(-2px);
                box-shadow: 0 4px 24px rgba(255, 70, 85, 0.15);
            }}

            .lineup-card.favorite {{
                border-left: 3px solid {VALORANT_FAVORITE_BORDER};
            }}

            .lineup-card .card-title {{
                color: {VALORANT_RED};
                font-size: 1.1rem;
                font-weight: bold;
                font-family: 'Impact', 'Arial Black', sans-serif;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}

            .lineup-card .card-fav-star {{
                color: {VALORANT_GOLD};
                font-size: 1.2rem;
                margin-left: 6px;
            }}

            /* ==========================================
               Animations
               ========================================== */
            @keyframes fadeInUp {{
                from {{
                    opacity: 0;
                    transform: translateY(20px);
                }}
                to {{
                    opacity: 1;
                    transform: translateY(0);
                }}
            }}

            @keyframes pulseGold {{
                0%   {{ box-shadow: 0 0 0 0 rgba(255, 215, 0, 0.5); }}
                70%  {{ box-shadow: 0 0 0 8px rgba(255, 215, 0, 0); }}
                100% {{ box-shadow: 0 0 0 0 rgba(255, 215, 0, 0); }}
            }}

            .lineup-card {{
                animation: fadeInUp 0.4s ease-out both;
            }}
            .lineup-card:nth-child(1)  {{ animation-delay: 0.05s; }}
            .lineup-card:nth-child(2)  {{ animation-delay: 0.10s; }}
            .lineup-card:nth-child(3)  {{ animation-delay: 0.15s; }}
            .lineup-card:nth-child(4)  {{ animation-delay: 0.20s; }}
            .lineup-card:nth-child(5)  {{ animation-delay: 0.25s; }}
            .lineup-card:nth-child(6)  {{ animation-delay: 0.30s; }}
            .lineup-card:nth-child(7)  {{ animation-delay: 0.35s; }}
            .lineup-card:nth-child(8)  {{ animation-delay: 0.40s; }}
            .lineup-card:nth-child(9)  {{ animation-delay: 0.45s; }}
            .lineup-card:nth-child(10) {{ animation-delay: 0.50s; }}
            .lineup-card:nth-child(11) {{ animation-delay: 0.55s; }}
            .lineup-card:nth-child(12) {{ animation-delay: 0.60s; }}

            .favorite-pulse {{
                animation: pulseGold 0.6s ease-out;
            }}

            /* ==========================================
               Collapsible / Expander
               ========================================== */
            details {{
                border: 1px solid {VALORANT_BORDER} !important;
                border-radius: 6px !important;
                background: rgba(15, 25, 35, 0.6) !important;
                margin: 8px 0;
            }}
            details summary {{
                color: {VALORANT_CYAN} !important;
            }}

            /* ==========================================
               Scrollbar
               ========================================== */
            ::-webkit-scrollbar {{
                width: 8px;
                height: 8px;
            }}
            ::-webkit-scrollbar-track {{
                background: {VALORANT_DARK_BG};
            }}
            ::-webkit-scrollbar-thumb {{
                background: {VALORANT_BORDER};
                border-radius: 4px;
            }}
            ::-webkit-scrollbar-thumb:hover {{
                background: {VALORANT_RED};
            }}

            /* ==========================================
               Empty State
               ========================================== */
            .empty-state {{
                text-align: center;
                padding: 4rem 1rem;
            }}
            .empty-state h2 {{
                color: {VALORANT_CYAN} !important;
                margin-bottom: 0.5rem;
            }}
            .empty-state p {{
                color: {VALORANT_TEXT};
                opacity: 0.7;
                font-size: 1.05rem;
            }}

            /* ==========================================
               View Toggle Radio
               ========================================== */
            div[data-testid="stRadio"] > div {{
                gap: 8px;
            }}

            /* ==========================================
               Accessibility — respect reduced motion
               ========================================== */
            @media (prefers-reduced-motion: reduce) {{
                .lineup-card {{
                    animation: none !important;
                }}
            }}

            /* ==========================================
               Media preview inside cards
               ========================================== */
            .lineup-card img {{
                border-radius: 6px;
                max-height: 240px;
                object-fit: cover;
                width: 100%;
            }}

        </style>
        """,
        unsafe_allow_html=True,
    )
