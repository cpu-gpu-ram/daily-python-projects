# constants.py
# Shared config values. Real numbers are fine to fill in here directly —
# this file has no logic, so it doesn't break the "figure it out yourself" rule.

# --- Window ---
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 640
FPS = 60
GAME_TITLE = "Codes & Curses"

# --- Colors (RGB tuples) ---
BG_COLOR = (16, 18, 30)
DAY_COLOR = (24, 30, 45)
NIGHT_COLOR = (8, 10, 18)
FLOOR_COLOR = (28, 32, 55)
WALL_COLOR = (90, 100, 150)
PLAYER_COLOR = (210, 180, 130)
PLAYER_MAGIC_COLOR = (140, 200, 255)
PLAYER_TECH_COLOR = (180, 220, 140)
ENEMY_COLOR = (220, 90, 90)
HP_BAR_BG_COLOR = (40, 40, 40)
HP_BAR_FILL_COLOR = (200, 60, 60)
TEXT_COLOR = (235, 235, 235)
GUIDE_TEXT_COLOR = (168, 214, 255)

# --- Player ---
PLAYER_SPEED = 180      # pixels per second
PLAYER_START_HP = 10
DAY_LENGTH_SECONDS = 40
NIGHT_LENGTH_SECONDS = 40

# --- Tile / World ---
TILE_SIZE = 32         # pixels per tile

# --- Class system ---
CLASS_MAGIC = "magic"
CLASS_TECH = "tech"
