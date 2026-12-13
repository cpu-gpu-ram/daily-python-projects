# player.py
# The player character. Movement, health, and (later) class-specific
# behavior (Magic vs Tech) hook in here.

import pygame
from pygame.math import Vector2
from constants import (
    PLAYER_COLOR,
    PLAYER_MAGIC_COLOR,
    PLAYER_TECH_COLOR,
    PLAYER_SPEED,
    PLAYER_START_HP,
    CLASS_MAGIC,
    TILE_SIZE,
)


class Player:
    def __init__(self, x, y):
        self.pos = Vector2(x, y)
        self.size = TILE_SIZE - 4
        self.rect = pygame.Rect(int(self.pos.x), int(self.pos.y), self.size, self.size)
        self.speed = PLAYER_SPEED
        self.max_hp = PLAYER_START_HP
        self.current_hp = PLAYER_START_HP
        self.class_type = CLASS_MAGIC
        self.color = PLAYER_COLOR
        self.velocity = Vector2(0, 0)
        self.invulnerable_time = 0.0

    def _update_color(self):
        if self.class_type == "magic":
            self.color = PLAYER_MAGIC_COLOR
        elif self.class_type == "tech":
            self.color = PLAYER_TECH_COLOR
        else:
            self.color = PLAYER_COLOR

    def handle_input(self, keys_pressed):
        self.velocity.x = 0
        self.velocity.y = 0

        if keys_pressed[pygame.K_a] or keys_pressed[pygame.K_LEFT]:
            self.velocity.x = -1
        if keys_pressed[pygame.K_d] or keys_pressed[pygame.K_RIGHT]:
            self.velocity.x = 1
        if keys_pressed[pygame.K_w] or keys_pressed[pygame.K_UP]:
            self.velocity.y = -1
        if keys_pressed[pygame.K_s] or keys_pressed[pygame.K_DOWN]:
            self.velocity.y = 1

        if self.velocity.length_squared() > 0:
            self.velocity = self.velocity.normalize()

    def update(self, dt, world):
        if self.invulnerable_time > 0:
            self.invulnerable_time = max(self.invulnerable_time - dt, 0)

        movement = self.velocity * self.speed * dt
        self._move_axis(movement.x, 0, world)
        self._move_axis(0, movement.y, world)
        self._update_color()

    def _move_axis(self, dx, dy, world):
        if dx == 0 and dy == 0:
            return

        remaining_x = dx
        remaining_y = dy
        step_x = 1 if dx > 0 else -1 if dx < 0 else 0
        step_y = 1 if dy > 0 else -1 if dy < 0 else 0

        while abs(remaining_x) >= 1 or abs(remaining_y) >= 1:
            if step_x != 0 and abs(remaining_x) >= 1:
                self.pos.x += step_x
                remaining_x -= step_x
                self.rect.x = int(round(self.pos.x))
                if self._collides(world):
                    self.pos.x -= step_x
                    self.rect.x = int(round(self.pos.x))
                    remaining_x = 0
                    break
            if step_y != 0 and abs(remaining_y) >= 1:
                self.pos.y += step_y
                remaining_y -= step_y
                self.rect.y = int(round(self.pos.y))
                if self._collides(world):
                    self.pos.y -= step_y
                    self.rect.y = int(round(self.pos.y))
                    remaining_y = 0
                    break
            if step_x == 0 and step_y == 0:
                break

        self.rect.topleft = (int(round(self.pos.x)), int(round(self.pos.y)))

    def _collides(self, world):
        corners = [
            (self.rect.left, self.rect.top),
            (self.rect.right - 1, self.rect.top),
            (self.rect.left, self.rect.bottom - 1),
            (self.rect.right - 1, self.rect.bottom - 1),
        ]
        return any(world.is_solid(x, y) for x, y in corners)

    def take_damage(self, amount):
        if self.invulnerable_time > 0 or amount <= 0:
            return

        self.current_hp = max(self.current_hp - amount, 0)
        self.invulnerable_time = 0.5

    def heal(self, amount):
        if amount <= 0 or self.current_hp <= 0:
            return
        self.current_hp = min(self.current_hp + amount, self.max_hp)

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect)

    def handle_input(self, keys_pressed):
        self.velocity.x = 0
        self.velocity.y = 0

        if keys_pressed[pygame.K_a] or keys_pressed[pygame.K_LEFT]:
            self.velocity.x = -1
        if keys_pressed[pygame.K_d] or keys_pressed[pygame.K_RIGHT]:
            self.velocity.x = 1
        if keys_pressed[pygame.K_w] or keys_pressed[pygame.K_UP]:
            self.velocity.y = -1
        if keys_pressed[pygame.K_s] or keys_pressed[pygame.K_DOWN]:
            self.velocity.y = 1

        if self.velocity.length_squared() > 0:
            self.velocity = self.velocity.normalize()

    def update(self, dt, world):
        if self.invulnerable_time > 0:
            self.invulnerable_time = max(self.invulnerable_time - dt, 0)

        movement = self.velocity * self.speed * dt
        self._move_axis(movement.x, 0, world)
        self._move_axis(0, movement.y, world)

    def _move_axis(self, dx, dy, world):
        if dx == 0 and dy == 0:
            return

        remaining_x = dx
        remaining_y = dy
        step_x = 1 if dx > 0 else -1 if dx < 0 else 0
        step_y = 1 if dy > 0 else -1 if dy < 0 else 0

        while abs(remaining_x) >= 1 or abs(remaining_y) >= 1:
            if step_x != 0 and abs(remaining_x) >= 1:
                self.pos.x += step_x
                remaining_x -= step_x
                self.rect.x = int(round(self.pos.x))
                if self._collides(world):
                    self.pos.x -= step_x
                    self.rect.x = int(round(self.pos.x))
                    remaining_x = 0
                    break
            if step_y != 0 and abs(remaining_y) >= 1:
                self.pos.y += step_y
                remaining_y -= step_y
                self.rect.y = int(round(self.pos.y))
                if self._collides(world):
                    self.pos.y -= step_y
                    self.rect.y = int(round(self.pos.y))
                    remaining_y = 0
                    break
            if step_x == 0 and step_y == 0:
                break

        self.rect.topleft = (int(round(self.pos.x)), int(round(self.pos.y)))

    def _collides(self, world):
        corners = [
            (self.rect.left, self.rect.top),
            (self.rect.right - 1, self.rect.top),
            (self.rect.left, self.rect.bottom - 1),
            (self.rect.right - 1, self.rect.bottom - 1),
        ]
        return any(world.is_solid(x, y) for x, y in corners)

    def take_damage(self, amount):
        if self.invulnerable_time > 0 or amount <= 0:
            return

        self.current_hp = max(self.current_hp - amount, 0)
        self.invulnerable_time = 0.5

    def draw(self, screen):
        pygame.draw.rect(screen, PLAYER_COLOR, self.rect)
