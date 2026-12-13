# ui.py
# HUD elements — health bar, later inventory/menus.
# Keep this dumb and simple for a long time: it just draws things,
# it shouldn't contain game logic.

from constants import HP_BAR_BG_COLOR, HP_BAR_FILL_COLOR
import pygame


def draw_health_bar(screen, x, y, current_hp, max_hp):
    bar_width = 220
    bar_height = 18
    background_rect = pygame.Rect(x, y, bar_width, bar_height)
    fill_width = int((current_hp / max_hp) * (bar_width - 4)) if max_hp > 0 else 0
    fill_rect = pygame.Rect(x + 2, y + 2, fill_width, bar_height - 4)

    pygame.draw.rect(screen, HP_BAR_BG_COLOR, background_rect)
    pygame.draw.rect(screen, HP_BAR_FILL_COLOR, fill_rect)
    pygame.draw.rect(screen, (200, 200, 200), background_rect, 2)