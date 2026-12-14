# world.py
# Holds the tile grid / level layout and collision checks.
# Procedural generation (the real, seeded world-gen from the bible) comes
# later — start with a small hardcoded test level to get collision working.

import pygame
from constants import TILE_SIZE, SCREEN_WIDTH, SCREEN_HEIGHT, WALL_COLOR, FLOOR_COLOR


class World:
    def __init__(self):
        cols = SCREEN_WIDTH // TILE_SIZE
        rows = SCREEN_HEIGHT // TILE_SIZE
        self.grid = [[0 for _ in range(cols)] for _ in range(rows)]

        for x in range(cols):
            self.grid[0][x] = 1
            self.grid[rows - 1][x] = 1
        for y in range(rows):
            self.grid[y][0] = 1
            self.grid[y][cols - 1] = 1

        for x in range(4, cols - 4, 5):
            self.grid[rows // 3][x] = 1
            self.grid[(rows // 3) * 2][x] = 1
        for y in range(5, rows - 5, 5):
            self.grid[y][cols // 4] = 1
            self.grid[y][(cols * 3) // 4] = 1

        for x in range(8, 12):
            self.grid[rows // 2][x] = 0
            self.grid[rows // 2 + 1][x] = 0

    def is_solid(self, x, y):
        tile_x = int(x // TILE_SIZE)
        tile_y = int(y // TILE_SIZE)
        if tile_x < 0 or tile_y < 0:
            return True
        if tile_y >= len(self.grid) or tile_x >= len(self.grid[0]):
            return True
        return self.grid[tile_y][tile_x] == 1

    def update(self, dt):
        pass

    def draw(self, screen):
        screen.fill(FLOOR_COLOR)
        for row_index, row in enumerate(self.grid):
            for col_index, tile in enumerate(row):
                if tile != 1:
                    continue
                rect = pygame.Rect(
                    col_index * TILE_SIZE,
                    row_index * TILE_SIZE,
                    TILE_SIZE,
                    TILE_SIZE,
                )
                pygame.draw.rect(screen, WALL_COLOR, rect)
