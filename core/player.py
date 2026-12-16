"""پلیر مستقل از مرحله‌ها؛ مرحله‌های آینده می‌توانند از game.player استفاده کنند."""
import math
from pathlib import Path

import pygame


ROOT = Path(__file__).resolve().parent.parent
SHEET_PATH = ROOT / "assets" / "player.png"

COLS = 6
ROWS = 4
CHAR_HEIGHT = 110
DIRECTIONS = {"down": 0, "up": 1, "left": 2, "right": 3}
ALPHA_THRESHOLD = 40
MIN_PART_AREA = 16


def find_frame_rects(mask, sheet_size):
    sw, sh = sheet_size
    cell_w, cell_h = sw / COLS, sh / ROWS
    rects = [[None] * COLS for _ in range(ROWS)]

    for part in mask.get_bounding_rects():
        if part.w * part.h < MIN_PART_AREA:
            continue
        col = min(COLS - 1, int(part.centerx // cell_w))
        row = min(ROWS - 1, int(part.centery // cell_h))
        rects[row][col] = (
            part if rects[row][col] is None
            else rects[row][col].union(part)
        )

    for row in range(ROWS):
        for col in range(COLS):
            if rects[row][col] is None:
                rects[row][col] = pygame.Rect(
                    round(col * cell_w), round(row * cell_h),
                    round(cell_w), round(cell_h)
                )
    return rects


def load_animations():
    if not SHEET_PATH.is_file():
        raise FileNotFoundError(f"فایل کاراکتر پیدا نشد: {SHEET_PATH}")

    sheet = pygame.image.load(str(SHEET_PATH)).convert_alpha()
    mask = pygame.mask.from_surface(sheet, ALPHA_THRESHOLD)
    clean = mask.to_surface(setsurface=sheet, unsetcolor=(0, 0, 0, 0))
    rects = find_frame_rects(mask, sheet.get_size())

    row_top = [min(r.top for r in row) for row in rects]
    offsets = [
        [rects[r][c].top - row_top[r] for c in range(COLS)]
        for r in range(ROWS)
    ]
    canvas_w = max(r.w for row in rects for r in row)
    canvas_h = max(
        rects[r][c].h + offsets[r][c]
        for r in range(ROWS) for c in range(COLS)
    )

    scale = CHAR_HEIGHT / canvas_h
    out_w = max(1, round(canvas_w * scale))
    animations = {}

    for name, row in DIRECTIONS.items():
        frames = []
        for col in range(COLS):
            rect = rects[row][col]
            canvas = pygame.Surface((canvas_w, canvas_h), pygame.SRCALPHA)
            x = (canvas_w - rect.w) // 2
            canvas.blit(clean, (x, offsets[row][col]), rect)
            frames.append(
                pygame.transform.smoothscale(canvas, (out_w, CHAR_HEIGHT))
            )
        animations[name] = frames

    return animations, out_w, CHAR_HEIGHT


class Player:
    def __init__(self):
        self.animations, self.width, self.height = load_animations()
        self.x = 450.0
        self.y = 300.0
        self.speed = 230.0
        self.direction = "down"
        self.frame_index = 0
        self.animation_timer = 0.0
        self.animation_speed = 0.11

    def update(self, dt, pressed, bounds):
        dx = int("right" in pressed) - int("left" in pressed)
        dy = int("down" in pressed) - int("up" in pressed)
        moving = dx != 0 or dy != 0

        if moving:
            if dy < 0:
                self.direction = "up"
            elif dy > 0:
                self.direction = "down"
            elif dx < 0:
                self.direction = "left"
            else:
                self.direction = "right"

            length = math.sqrt(dx * dx + dy * dy)
            self.x += dx / length * self.speed * dt
            self.y += dy / length * self.speed * dt

            self.animation_timer += dt
            while self.animation_timer >= self.animation_speed:
                self.animation_timer -= self.animation_speed
                self.frame_index = (self.frame_index + 1) % COLS
        else:
            self.frame_index = 0
            self.animation_timer = 0.0

        width, height = bounds
        self.x = max(self.width / 2, min(width - self.width / 2, self.x))
        self.y = max(self.height / 2, min(height - self.height / 2, self.y))

    def draw(self, surface):
        frame = self.animations[self.direction][self.frame_index]
        rect = frame.get_rect(center=(round(self.x), round(self.y)))
        surface.blit(frame, rect)
