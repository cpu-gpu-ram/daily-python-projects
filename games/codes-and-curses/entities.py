# entities.py
# Base class for anything that isn't the player but exists in the world:
# enemies, later NPCs. Start with ONE simple enemy type — do not build
# the full 15+ enemy roster from the bible yet.

import pygame
from pygame.math import Vector2
from constants import TILE_SIZE, ENEMY_COLOR


class Entity:
    def __init__(self, x, y, hp):
        self.pos = Vector2(x, y)
        self.size = TILE_SIZE - 4
        self.rect = pygame.Rect(int(self.pos.x), int(self.pos.y), self.size, self.size)
        self.hp = hp
        self.max_hp = hp
        self.is_alive = hp > 0
        self.direction = Vector2(1, 0)
        self.speed = 80

    def update(self, dt, player, world, night=False):
        pass

    def take_damage(self, amount):
        if amount <= 0 or not self.is_alive:
            return
        self.hp = max(self.hp - amount, 0)
        self.is_alive = self.hp > 0

    def draw(self, screen):
        if not self.is_alive:
            return
        pygame.draw.rect(screen, ENEMY_COLOR, self.rect)

    def _collides(self, world):
        corners = [
            (self.rect.left, self.rect.top),
            (self.rect.right - 1, self.rect.top),
            (self.rect.left, self.rect.bottom - 1),
            (self.rect.right - 1, self.rect.bottom - 1),
        ]
        return any(world.is_solid(x, y) for x, y in corners)


class BasicEnemy(Entity):
    def __init__(self, x, y, hp=3):
        super().__init__(x, y, hp)
        self.direction = Vector2(-1, 0)
        self.speed = 80
        self.aggro_radius = 180
        self.rest_timer = 0.0

    def update(self, dt, player, world, night=False):
        if not self.is_alive:
            return

        target_vector = player.pos - self.pos
        target_distance = target_vector.length()
        idle = target_distance > self.aggro_radius

        if night and not idle:
            desired_speed = self.speed * 1.15
        elif not idle:
            desired_speed = self.speed
        else:
            desired_speed = self.speed * 0.6

        if not idle and target_distance > 1:
            direction = target_vector.normalize()
            movement = direction * desired_speed * dt
        else:
            movement = self.direction * desired_speed * dt

        self.pos += movement
        self.rect.topleft = (int(round(self.pos.x)), int(round(self.pos.y)))

        if self._collides(world):
            self.pos -= movement
            self.rect.topleft = (int(round(self.pos.x)), int(round(self.pos.y)))
            self.direction *= -1

        if idle and self.rest_timer <= 0:
            self.direction = self.direction.rotate(90)
            self.rest_timer = 1.2

        if self.rest_timer > 0:
            self.rest_timer = max(self.rest_timer - dt, 0)

        if self.rect.colliderect(player.rect):
            return
