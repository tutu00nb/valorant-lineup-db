"""VALORANT Tactical Lineup Database — Configuration constants."""

from pathlib import Path

# --- Paths ---
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_FILE = PROJECT_ROOT / "data_storage.json"
MEDIA_DIR = PROJECT_ROOT / "media"

# --- App metadata ---
APP_TITLE = "VALORANT 战术点位库"
APP_ICON = "🎯"
APP_DESCRIPTION = "VALORANT 全英雄战术技能点位管理与分享平台"
DEFAULT_AGENT = "猎枭 (Sova)"

# --- Media ---
VIDEO_EXTENSIONS = (".mp4", ".webm", ".ogg", ".mov", ".avi")

# --- VALORANT Theme Colors ---
VALORANT_RED = "#ff4655"
VALORANT_CYAN = "#00ffcc"
VALORANT_YELLOW = "#ffff00"
VALORANT_GOLD = "#ffd700"
VALORANT_DARK_BG = "#0f1923"
VALORANT_SIDEBAR_BG = "#1a2733"
VALORANT_BORDER = "#2b3a4a"
VALORANT_TEXT = "#ece8e1"
VALORANT_CARD_BG = "rgba(26, 39, 51, 0.75)"
VALORANT_CARD_HOVER_BORDER = "#ff4655"
VALORANT_FAVORITE_BORDER = "#ffd700"

# --- Data schema ---
DATA_VERSION = 4
