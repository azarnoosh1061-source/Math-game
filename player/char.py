# player/char.py

import math
import os
import pygame


COLS = 6
ROWS = 4

CHAR_HEIGHT = 110

DIRECTIONS = {
    "down": 0,
    "up": 1,
    "left": 2,
    "right": 3,
}

ALPHA_THRESHOLD = 40
MIN_PART_AREA = 16


def find_frame_rects(mask, sheet_size):
    sw, sh = sheet_size

    cell_w = sw / COLS
    cell_h = sh / ROWS

    rects = [[None] * COLS for _ in range(ROWS)]

    for part in mask.get_bounding_rects():
        if part.w * part.h < MIN_PART_AREA:
            continue

        col = min(COLS - 1, int(part.centerx // cell_w))
        row = min(ROWS - 1, int(part.centery // cell_h))

        if rects[row][col] is None:
            rects[row][col] = part
        else:
            rects[row][col] = rects[row][col].union(part)

    for row in range(ROWS):
        for col in range(COLS):
            if rects[row][col] is None:
                rects[row][col] = pygame.Rect(
                    round(col * cell_w),
                    round(row * cell_h),
                    round(cell_w),
                    round(cell_h)
                )

    return rects


def load_animations():
    root = os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )

    candidates = [
        os.path.join(root, "player.png"),
        os.path.join(root, "assets", "player.png"),
    ]

    sprite_path = next(
        (p for p in candidates if os.path.isfile(p)),
        None
    )

    if sprite_path is None:
        raise FileNotFoundError("player.png not found")

    sheet = pygame.image.load(sprite_path).convert_alpha()

    mask = pygame.mask.from_surface(
        sheet,
        ALPHA_THRESHOLD
    )

    clean = mask.to_surface(
        setsurface=sheet,
        unsetcolor=(0, 0, 0, 0)
    )

    rects = find_frame_rects(mask, sheet.get_size())

    row_top = [
        min(rect.top for rect in row)
        for row in rects
    ]

    offsets = [
        [
            rects[r][c].top - row_top[r]
            for c in range(COLS)
        ]
        for r in range(ROWS)
    ]

    canvas_w = max(
        rect.w for row in rects for rect in row
    )

    canvas_h = max(
        rects[r][c].h + offsets[r][c]
        for r in range(ROWS)
        for c in range(COLS)
    )

    scale = CHAR_HEIGHT / canvas_h

    out_w = max(1, round(canvas_w * scale))

    animations = {}

    for name, row in DIRECTIONS.items():

        frames = []

        for col in range(COLS):

            rect = rects[row][col]

            canvas = pygame.Surface(
                (canvas_w, canvas_h),
                pygame.SRCALPHA
            )

            x = (canvas_w - rect.w) // 2

            canvas.blit(
                clean,
                (x, offsets[row][col]),
                rect
            )

            frame = pygame.transform.smoothscale(
                canvas,
                (out_w, CHAR_HEIGHT)
            )

            frames.append(frame)

        animations[name] = frames

    return animations, out_w, CHAR_HEIGHT


class Player:

    def __init__(self, x=450, y=300):

        self.x = float(x)
        self.y = float(y)

        self.speed = 230.0

        self.direction = "down"

        self.frame_index = 0
        self.animation_timer = 0.0
        self.animation_speed = 0.11

        self.width = 52
        self.height = 70

        self.animations = None
        self.sprite_error = None

        try:
            (
                self.animations,
                self.width,
                self.height
            ) = load_animations()

        except Exception as exc:
            self.sprite_error = str(exc)
            print("[Player Sprite Error]", exc)

    def update(self, dt, direction, bounds):

        dx, dy = direction

        moving = abs(dx) > 0.001 or abs(dy) > 0.001

        if moving:
        
            strength = min(1.0, math.hypot(dx, dy))
        
            if abs(dx) > abs(dy):
                dx = 1 if dx > 0 else -1
                dy = 0
        
                self.direction = "right" if dx > 0 else "left"
        
            else:
                dy = 1 if dy > 0 else -1
                dx = 0
        
                self.direction = "down" if dy > 0 else "up"
        
            self.x += dx * self.speed * strength * dt
            self.y += dy * self.speed * strength * dt
        
            self.animation_timer += dt
        
            while self.animation_timer >= self.animation_speed:
                self.animation_timer -= self.animation_speed
                self.frame_index = (self.frame_index + 1) % COLS
        
        else:
            self.frame_index = 0
            self.animation_timer = 0.0

        
        if bounds is not None:

            width, height = bounds
        
            self.x = max(
                self.width / 2,
                min(width - self.width / 2, self.x)
            )
        
            self.y = max(
                self.height / 2,
                min(height - self.height / 2, self.y)
            )

    def draw(self, surface, position=None):

        if position is None:
            position = (round(self.x), round(self.y))

        if self.animations:

            frame = self.animations[self.direction][
                self.frame_index
            ]

            rect = frame.get_rect(center=position)

            surface.blit(frame, rect)

        else:

            pygame.draw.circle(
                surface,
                (90, 130, 190),
                position,
                25
            )

            pygame.draw.circle(
                surface,
                (255, 255, 255),
                (position[0] - 8, position[1] - 5),
                4
            )

            pygame.draw.circle(
                surface,
                (255, 255, 255),
                (position[0] + 8, position[1] - 5),
                4
            )
