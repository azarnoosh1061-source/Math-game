# -*- coding: utf-8 -*-
"""Math Adventure - modular stage edition.

Player, movement, sprite loading, shared UI and the main loop remain here.
Stage classes and stage management are separated into their own modules.
Install: pip install pygame
Run:     python main.py
"""

import math
import os
import random
import sys
import traceback

from stage_manager import StageManager

import pygame


TITLE = "Math Adventure"
START_SIZE = (900, 600)
FPS = 60

BG = (235, 239, 245)
PANEL = (255, 255, 255)
INK = (42, 54, 73)
MUTED = (111, 123, 142)
BUTTON = (190, 205, 225)
BUTTON_HOVER = (140, 170, 210)
GOOD = (48, 145, 100)
BAD = (185, 70, 70)

SPRITE_CANDIDATES = (
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "player.png"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "player.png"),
)

COLS = 6
ROWS = 4
CHAR_HEIGHT = 110
DIRECTIONS = {"down": 0, "up": 1, "left": 2, "right": 3}
ALPHA_THRESHOLD = 40
MIN_PART_AREA = 16

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def shape_text(value):
        return get_display(arabic_reshaper.reshape(str(value)))

    PERSIAN_TEXT_AVAILABLE = True
except Exception:
    def shape_text(value):
        return str(value)

    PERSIAN_TEXT_AVAILABLE = False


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
                    round(col * cell_w), round(row * cell_h),
                    round(cell_w), round(cell_h)
                )
    return rects


def load_animations():
    sprite_path = next((p for p in SPRITE_CANDIDATES if os.path.isfile(p)), None)
    if sprite_path is None:
        raise FileNotFoundError(
            "player.png was not found. Put it beside main.py or inside assets."
        )

    sheet = pygame.image.load(sprite_path).convert_alpha()
    mask = pygame.mask.from_surface(sheet, ALPHA_THRESHOLD)
    clean = mask.to_surface(setsurface=sheet, unsetcolor=(0, 0, 0, 0))
    rects = find_frame_rects(mask, sheet.get_size())

    row_top = [min(rect.top for rect in row) for row in rects]
    offsets = [
        [rects[r][c].top - row_top[r] for c in range(COLS)]
        for r in range(ROWS)
    ]

    canvas_w = max(rect.w for row in rects for rect in row)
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
            frames.append(pygame.transform.smoothscale(canvas, (out_w, CHAR_HEIGHT)))
        animations[name] = frames

    return animations, out_w, CHAR_HEIGHT


class Player:
    def __init__(self, start_x=450, start_y=300):
        self.x = float(start_x)
        self.y = float(start_y)
        self.speed = 230.0
        self.direction = "down"
        self.frame_index = 0
        self.animation_timer = 0.0
        self.animation_speed = 0.11
        self.animations = None
        self.width = 52
        self.height = 70
        self.sprite_error = None
        try:
            self.animations, self.width, self.height = load_animations()
        except Exception as exc:
            self.sprite_error = str(exc)
            print("[Sprite fallback]", self.sprite_error)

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
        if self.animations:
            frame = self.animations[self.direction][self.frame_index]
            rect = frame.get_rect(center=(round(self.x), round(self.y)))
            surface.blit(frame, rect)
        else:
            pygame.draw.circle(surface, (90, 130, 190), (int(self.x), int(self.y)), 25)
            pygame.draw.circle(surface, (255, 255, 255), (int(self.x - 8), int(self.y - 5)), 4)
            pygame.draw.circle(surface, (255, 255, 255), (int(self.x + 8), int(self.y - 5)), 4)
            pygame.draw.circle(surface, INK, (int(self.x - 8), int(self.y - 5)), 2)
            pygame.draw.circle(surface, INK, (int(self.x + 8), int(self.y - 5)), 2)


def draw_text(surface, text, font, color, center):
    image = font.render(shape_text(text), True, color)
    rect = image.get_rect(center=center)
    surface.blit(image, rect)
    return rect


def rounded_button(surface, rect, label, font, mouse_pos, active=False):
    hovered = rect.collidepoint(mouse_pos)
    color = BUTTON_HOVER if (hovered or active) else BUTTON
    pygame.draw.rect(surface, color, rect, border_radius=13)
    pygame.draw.rect(surface, (255, 255, 255), rect, 2, border_radius=13)
    draw_text(surface, label, font, INK, rect.center)


def draw_arrow(surface, name, rect, color=(255, 255, 255)):
    cx, cy = rect.center
    s = rect.w * 0.22
    points = {
        "up": [(cx, cy - s), (cx - s, cy + s * 0.7), (cx + s, cy + s * 0.7)],
        "down": [(cx, cy + s), (cx - s, cy - s * 0.7), (cx + s, cy - s * 0.7)],
        "left": [(cx - s, cy), (cx + s * 0.7, cy - s), (cx + s * 0.7, cy + s)],
        "right": [(cx + s, cy), (cx - s * 0.7, cy - s), (cx - s * 0.7, cy + s)],
    }
    pygame.draw.polygon(surface, color, points[name])


def control_buttons(screen):
    w, h = screen.get_size()
    size = max(44, min(58, int(min(w, h) * 0.10)))
    margin = 20
    center_x = margin + size * 1.5
    center_y = h - margin - size * 1.5
    return {
        "up": pygame.Rect(center_x - size // 2, center_y - size * 1.5, size, size),
        "down": pygame.Rect(center_x - size // 2, center_y + size // 2, size, size),
        "left": pygame.Rect(center_x - size * 1.5, center_y - size // 2, size, size),
        "right": pygame.Rect(center_x + size // 2, center_y - size // 2, size, size),
    }


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode(START_SIZE, pygame.RESIZABLE)
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        self.font = pygame.font.Font(None, 30)
        self.small_font = pygame.font.Font(None, 21)
        self.title_font = pygame.font.Font(None, 47)

        # Stage system is separate; player, movement and shared UI stay here.
        self.Player = Player
        self.control_buttons = control_buttons
        self.draw_text = draw_text
        self.rounded_button = rounded_button
        self.draw_arrow = draw_arrow
        self.BG, self.PANEL, self.INK, self.MUTED = BG, PANEL, INK, MUTED
        self.BUTTON, self.BUTTON_HOVER = BUTTON, BUTTON_HOVER
        self.GOOD, self.BAD = GOOD, BAD

        self.stage_manager = StageManager(self)
        self.stage_cards = []
        self.last_error = ""
        self.menu_scroll = 0
        self.discover_stages()

    @property
    def stages(self):
        return self.stage_manager.stages

    @property
    def current_stage(self):
        return self.stage_manager.current_stage

    @current_stage.setter
    def current_stage(self, value):
        self.stage_manager.current_stage = value

    def discover_stages(self):
        self.stage_manager.discover_stages()
        if self.stage_manager.last_error:
            self.last_error = self.stage_manager.last_error

    def open_stage(self, stage_class):
        self.stage_manager.open_stage(stage_class)
        self.last_error = self.stage_manager.last_error

    def draw_menu(self):
        self.screen.fill(BG)
        w, h = self.screen.get_size()
        draw_text(self.screen, "MATH ADVENTURE", self.title_font, INK, (w // 2, 68))
        draw_text(self.screen, "Choose a stage", self.small_font, MUTED, (w // 2, 108))

        panel = pygame.Rect(30, 140, w - 60, h - 185)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=18)
        self.stage_cards = []

        card_h = 82
        gap = 13
        y = panel.y + 18 - self.menu_scroll
        inner_x = panel.x + 18
        inner_w = panel.w - 36
        old_clip = self.screen.get_clip()
        self.screen.set_clip(panel.inflate(-8, -8))

        for index, stage_class in enumerate(self.stages, 1):
            rect = pygame.Rect(inner_x, y, inner_w, card_h)
            self.stage_cards.append((rect, stage_class))
            if rect.bottom >= panel.top and rect.top <= panel.bottom:
                pygame.draw.rect(self.screen, (232, 238, 247), rect, border_radius=13)
                pygame.draw.rect(self.screen, BUTTON, rect, 2, border_radius=13)
                draw_text(self.screen, f"{index}. {stage_class.STAGE_NAME}",
                          self.font, INK, (rect.centerx, rect.centery - 11))
                draw_text(self.screen, stage_class.STAGE_DESCRIPTION,
                          self.small_font, MUTED, (rect.centerx, rect.centery + 17))
            y += card_h + gap

        self.screen.set_clip(old_clip)
        if self.last_error:
            draw_text(self.screen, self.last_error[:90], self.small_font, BAD,
                      (w // 2, h - 17))

    def handle_menu_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                for rect, stage_class in self.stage_cards:
                    if rect.collidepoint(event.pos):
                        self.open_stage(stage_class)
                        break
            elif event.button == 4:
                self.menu_scroll = max(0, self.menu_scroll - 45)
            elif event.button == 5:
                self.menu_scroll += 45
        elif event.type == pygame.FINGERDOWN:
            pos = (int(event.x * self.screen.get_width()),
                   int(event.y * self.screen.get_height()))
            for rect, stage_class in self.stage_cards:
                if rect.collidepoint(pos):
                    self.open_stage(stage_class)
                    break
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_DOWN:
                self.menu_scroll += 45
            elif event.key == pygame.K_UP:
                self.menu_scroll = max(0, self.menu_scroll - 45)
            elif event.key == pygame.K_r:
                self.discover_stages()
                self.menu_scroll = 0

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    continue
                if event.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
                    continue
                if self.current_stage is None:
                    self.handle_menu_event(event)
                else:
                    try:
                        self.current_stage.handle_event(event)
                    except Exception as exc:
                        self.current_stage = None
                        self.last_error = f"Stage closed after an error: {exc}"
                        traceback.print_exc()

            if self.current_stage is None:
                self.draw_menu()
            else:
                try:
                    self.current_stage.update(dt)
                    self.current_stage.draw(self.screen)
                except Exception as exc:
                    self.current_stage = None
                    self.last_error = f"Stage closed after an error: {exc}"
                    traceback.print_exc()
                    self.draw_menu()

            pygame.display.flip()

        pygame.quit()


def main():
    Game().run()


if __name__ == "__main__":
    main()
