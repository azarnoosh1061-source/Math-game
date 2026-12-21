# -*- coding: utf-8 -*-
"""Chunk generation, caching and rendering for stage 4."""

import math
import random
from collections import OrderedDict

import pygame


class Chunk:
    SIZE = 512
    TILE_SIZE = 100

    COLORS = (
        (54, 100, 72),
        (50, 94, 68),
        (57, 103, 74),
    )

    def __init__(self, chunk_x, chunk_y):
        self.chunk_x = chunk_x
        self.chunk_y = chunk_y
        self.x = chunk_x * self.SIZE
        self.y = chunk_y * self.SIZE

        seed = (
            chunk_x * 73856093
            ^ chunk_y * 19349663
            ^ 4182
        )
        rng = random.Random(seed)

        self.decorations = [
            {
                "x": rng.randint(10, self.SIZE - 10),
                "y": rng.randint(10, self.SIZE - 10),
                "kind": rng.choice(("grass", "stone", "flower")),
                "size": rng.randint(3, 8),
            }
            for _ in range(35)
        ]

        self.surface = pygame.Surface(
            (self.SIZE, self.SIZE)
        ).convert()
        self.render()

    def render(self):
        surface = self.surface
        surface.fill((48, 91, 67))

        start_x = (self.x // self.TILE_SIZE) * self.TILE_SIZE
        start_y = (self.y // self.TILE_SIZE) * self.TILE_SIZE
        end_x = self.x + self.SIZE
        end_y = self.y + self.SIZE

        for wy in range(start_y, end_y, self.TILE_SIZE):
            for wx in range(start_x, end_x, self.TILE_SIZE):
                variation = (
                    (wx // self.TILE_SIZE * 13)
                    + (wy // self.TILE_SIZE * 7)
                ) % 3

                rect = pygame.Rect(
                    wx - self.x,
                    wy - self.y,
                    min(self.TILE_SIZE, end_x - wx),
                    min(self.TILE_SIZE, end_y - wy),
                )
                pygame.draw.rect(surface, self.COLORS[variation], rect)
                pygame.draw.rect(surface, (45, 84, 61), rect, 1)

        for item in self.decorations:
            x, y, size = item["x"], item["y"], item["size"]

            if item["kind"] == "grass":
                pygame.draw.line(
                    surface, (106, 143, 89),
                    (x, y), (x + size, y - size), 2
                )
            elif item["kind"] == "stone":
                pygame.draw.circle(surface, (112, 124, 112), (x, y), size)
            else:
                pygame.draw.circle(
                    surface, (205, 190, 130),
                    (x, y), max(2, size // 2)
                )

    def draw(self, screen, camera):
        screen.blit(
            self.surface,
            (round(self.x - camera.x), round(self.y - camera.y)),
        )


class ChunkManager:
    LOAD_RADIUS = 2
    CACHE_LIMIT = 36

    def __init__(self):
        self.chunks = {}
        self.cache = OrderedDict()
        self.center_chunk = None

    def update(self, player_x, player_y):
        cx = math.floor(player_x / Chunk.SIZE)
        cy = math.floor(player_y / Chunk.SIZE)

        if self.center_chunk == (cx, cy):
            return

        self.center_chunk = (cx, cy)
        required = set()

        for y in range(cy - self.LOAD_RADIUS, cy + self.LOAD_RADIUS + 1):
            for x in range(cx - self.LOAD_RADIUS, cx + self.LOAD_RADIUS + 1):
                key = (x, y)
                required.add(key)

                if key in self.chunks:
                    continue

                if key in self.cache:
                    chunk = self.cache.pop(key)
                    self.cache[key] = chunk
                else:
                    chunk = Chunk(x, y)
                    self.cache[key] = chunk

                self.chunks[key] = chunk

        for key in list(self.chunks):
            if key not in required:
                del self.chunks[key]

        while len(self.cache) > self.CACHE_LIMIT:
            self.cache.popitem(last=False)

    def draw(self, screen, camera):
        screen.fill((48, 91, 67))

        screen_w, screen_h = screen.get_size()
        left, top = camera.x, camera.y
        right, bottom = left + screen_w, top + screen_h

        for chunk in self.chunks.values():
            if (
                chunk.x + Chunk.SIZE <= left
                or chunk.y + Chunk.SIZE <= top
                or chunk.x >= right
                or chunk.y >= bottom
            ):
                continue

            chunk.draw(screen, camera)
