# -*- coding: utf-8 -*-
"""Number mob spawning, AI, freezing, collection and rendering."""

import math
import random

import pygame

from .world import Chunk


class MobManager:
    MAX_MOBS = 128

    # A visited chunk gets either zero or one mob.
    SPAWN_CHANCE = 0.58
    MOB_RADIUS = 23
    HITBOX_RADIUS = 27
    NEGATIVE_CHANCE = 0.05
    CORRECT_VALUE_WEIGHT = 1.10
    MIN_MOB_DISTANCE = 86
    SPAWN_ATTEMPTS = 60

    ALERT_DISTANCE = 300.0
    ALERT_RELEASE_DISTANCE = 410.0

    WANDER_SPEED = 42.0
    ESCAPE_SPEED = 142.0

    def __init__(self, game):
        self.game = game
        self.mobs = []
        self.visited_chunks = set()
        self.preferred_value = None

        self.glow = pygame.Surface(
            (self.MOB_RADIUS * 4, self.MOB_RADIUS * 4),
            pygame.SRCALPHA,
        )
        pygame.draw.circle(
            self.glow,
            (130, 220, 180, 25),
            (self.MOB_RADIUS * 2, self.MOB_RADIUS * 2),
            self.MOB_RADIUS * 2,
        )

    @staticmethod
    def distance(x1, y1, x2, y2):
        return math.hypot(x2 - x1, y2 - y1)

    @staticmethod
    def normalize(x, y):
        length = math.hypot(x, y)
        if length < 0.0001:
            return 0.0, 0.0
        return x / length, y / length

    def _position_available(self, x, y):
        for mob in self.mobs:
            if self.distance(x, y, mob["x"], mob["y"]) < self.MIN_MOB_DISTANCE:
                return False
        return True

    def _spawn_in_chunk(self, chunk_key, player):
        if random.random() > self.SPAWN_CHANCE:
            return

        chunk_x, chunk_y = chunk_key
        left = chunk_x * Chunk.SIZE
        top = chunk_y * Chunk.SIZE

        for _ in range(self.SPAWN_ATTEMPTS):
            x = left + random.randint(
                self.MOB_RADIUS + 15,
                Chunk.SIZE - self.MOB_RADIUS - 15,
            )
            y = top + random.randint(
                self.MOB_RADIUS + 15,
                Chunk.SIZE - self.MOB_RADIUS - 15,
            )

            if self.distance(x, y, player.x, player.y) < 145:
                continue
            if not self._position_available(x, y):
                continue

            if len(self.mobs) >= self.MAX_MOBS:
                # The oldest mob is discarded when the global cap is reached.
                self.mobs.pop(0)

            weights = [
                self.CORRECT_VALUE_WEIGHT
                if number == self.preferred_value
                else 1.0
                for number in range(1, 13)
            ]
            value = random.choices(
                range(1, 13),
                weights=weights,
                k=1,
            )[0]

            if random.random() < self.NEGATIVE_CHANCE:
                value = -value

            self.mobs.append({
                "x": float(x),
                "y": float(y),
                "value": value,
                "angle": random.random() * math.tau,
                "wander_timer": random.uniform(0.7, 3.0),
                "alert": False,
                "alive": True,
            })
            return

    def update_spawning(self, loaded_chunks, player):
        for key in loaded_chunks:
            if key in self.visited_chunks:
                continue

            self.visited_chunks.add(key)
            self._spawn_in_chunk(key, player)

    def _separation(self, mob):
        push_x = 0.0
        push_y = 0.0

        for other in self.mobs:
            if other is mob or not other["alive"]:
                continue

            dx = mob["x"] - other["x"]
            dy = mob["y"] - other["y"]
            distance = math.hypot(dx, dy)

            if 0.001 < distance < self.MIN_MOB_DISTANCE:
                strength = (
                    self.MIN_MOB_DISTANCE - distance
                ) / self.MIN_MOB_DISTANCE
                push_x += (dx / distance) * strength
                push_y += (dy / distance) * strength

        return push_x, push_y

    def _update_one(self, mob, player, dt):
        dx = player.x - mob["x"]
        dy = player.y - mob["y"]
        distance = math.hypot(dx, dy)

        if distance < self.ALERT_DISTANCE:
            mob["alert"] = True
        elif distance > self.ALERT_RELEASE_DISTANCE:
            mob["alert"] = False

        sep_x, sep_y = self._separation(mob)

        if mob["alert"] and distance > 0.001:
            move_x = -dx / distance + sep_x * 1.5
            move_y = -dy / distance + sep_y * 1.5
            move_x, move_y = self.normalize(move_x, move_y)
            speed = self.ESCAPE_SPEED
        else:
            mob["wander_timer"] -= dt

            if mob["wander_timer"] <= 0:
                mob["angle"] += random.uniform(-1.35, 1.35)
                mob["wander_timer"] = random.uniform(1.0, 3.2)

            move_x = math.cos(mob["angle"]) + sep_x * 2.0
            move_y = math.sin(mob["angle"]) + sep_y * 2.0

            move_x, move_y = self.normalize(move_x, move_y)
            speed = self.WANDER_SPEED

        mob["x"] += move_x * speed * dt
        mob["y"] += move_y * speed * dt

        # Keep separation from nearby mobs without clamping to the
        # original spawn chunk.
        for other in self.mobs:
            if other is mob or not other["alive"]:
                continue

            dx = mob["x"] - other["x"]
            dy = mob["y"] - other["y"]
            distance = math.hypot(dx, dy)

            if distance < self.MIN_MOB_DISTANCE:
                if distance < 0.001:
                    dx, dy = random.choice(
                        ((1.0, 0.0), (-1.0, 0.0),
                         (0.0, 1.0), (0.0, -1.0))
                    )
                    distance = 1.0

                push = self.MIN_MOB_DISTANCE - distance
                mob["x"] += (dx / distance) * push
                mob["y"] += (dy / distance) * push


    def update(self, loaded_chunks, player, dt):
        # Streaming only: determine the chunk from the mob's current
        # world position. Its spawn chunk never constrains its movement.
        for mob in self.mobs:
            if not mob["alive"]:
                continue

            current_chunk = (
                math.floor(mob["x"] / Chunk.SIZE),
                math.floor(mob["y"] / Chunk.SIZE),
            )
            if current_chunk in loaded_chunks:
                self._update_one(mob, player, dt)

    def collect_near_player(self, player, player_radius):
        collected = []

        for mob in self.mobs[:]:
            if not mob["alive"]:
                continue

            distance = self.distance(
                player.x, player.y, mob["x"], mob["y"]
            )
            if distance < player_radius + self.HITBOX_RADIUS:
                mob["alive"] = False
                self.mobs.remove(mob)
                collected.append(mob)

        return collected

    def draw(self, screen, camera, loaded_chunks, elapsed_time):
        for mob in self.mobs:
            if not mob["alive"]:
                continue

            current_chunk = (
                math.floor(mob["x"] / Chunk.SIZE),
                math.floor(mob["y"] / Chunk.SIZE),
            )
            if current_chunk not in loaded_chunks:
                continue

            x, y = camera.world_to_screen(mob["x"], mob["y"])
            bob = int(math.sin(elapsed_time * 3.0 + mob["angle"]) * 2)
            y += bob
            radius = self.MOB_RADIUS

            pygame.draw.ellipse(
                screen, (30, 48, 39),
                (x - 20, y + 17, 40, 12),
            )
            screen.blit(
                self.glow,
                (x - radius * 2, y - radius * 2),
            )

            if mob["value"] < 0:
                body = (242, 145, 170) if mob["alert"] else (224, 125, 155)
                border = (145, 55, 85)
            else:
                body = (246, 224, 112) if mob["alert"] else (112, 218, 180)
                border = (132, 83, 35) if mob["alert"] else (35, 112, 83)

            pygame.draw.circle(screen, body, (x, y), radius)
            pygame.draw.circle(screen, border, (x, y), radius, 3)

            # The number is deliberately centered and high-contrast.
            self.game.draw_text(
                screen,
                str(mob["value"]),
                self.game.small_font,
                (24, 43, 48),
                (x, y),
            )

            if mob["alert"]:
                pygame.draw.circle(
                    screen, (255, 90, 75), (x, y - 36), 5
                )

            # Sparkle only on positive mobs matching the current answer.
            if (
                mob["value"] > 0
                and mob["value"] == self.preferred_value
            ):
                phase = elapsed_time * 5.0 + mob["angle"]
                for index in range(4):
                    angle = phase + index * (math.tau / 4)
                    distance = radius + 7 + math.sin(
                        phase * 1.7 + index
                    ) * 3
                    sx = int(x + math.cos(angle) * distance)
                    sy = int(y + math.sin(angle) * distance)
                    sparkle_size = 2 + int(
                        (math.sin(phase * 2.0 + index) + 1) * 1.5
                    )
                    pygame.draw.circle(
                        screen,
                        (255, 250, 190),
                        (sx, sy),
                        sparkle_size,
                    )
