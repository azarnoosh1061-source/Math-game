# -*- coding: utf-8 -*-
"""Stage 2: Character movement test. Player and controls remain in main.py."""

import pygame


class MovementTestStage:
    STAGE_NAME = "آزمایش حرکت کاراکتر"
    STAGE_DESCRIPTION = "حرکت در چهار جهت با صفحه‌کلید یا لمس"

    def __init__(self, game):
        self.game = game
        self.player = self.game.Player(
            game.screen.get_width() / 2, game.screen.get_height() / 2
        )
        self.buttons = self.game.control_buttons(game.screen)
        self.touch_directions = set()

    def direction_at(self, pos):
        for name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                return name
        return None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.game.current_stage = None
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            direction = self.direction_at(event.pos)
            if direction:
                self.touch_directions.add(direction)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.touch_directions.clear()
        elif event.type == pygame.FINGERDOWN:
            pos = (int(event.x * self.game.screen.get_width()),
                   int(event.y * self.game.screen.get_height()))
            direction = self.direction_at(pos)
            if direction:
                self.touch_directions.add(direction)
        elif event.type == pygame.FINGERUP:
            self.touch_directions.clear()
        elif event.type == pygame.VIDEORESIZE:
            self.buttons = self.game.control_buttons(self.game.screen)

    def update(self, dt):
        pressed = set(self.touch_directions)
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            pressed.add("up")
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            pressed.add("down")
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            pressed.add("left")
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            pressed.add("right")
        self.player.update(dt, pressed, self.game.screen.get_size())
        self.buttons = self.game.control_buttons(self.game.screen)
        self.pressed = pressed

    def draw(self, screen):
        screen.fill(self.game.BG)
        w, h = screen.get_size()
        self.game.draw_text(screen, "CHARACTER TEST", self.game.title_font,
                            self.game.INK, (w // 2, 42))
        self.game.draw_text(
            screen, "Move with arrows / WASD or touch the controls",
            self.game.small_font, self.game.MUTED, (w // 2, 82)
        )
        self.player.draw(screen)
        for name, rect in self.buttons.items():
            color = (self.game.BUTTON_HOVER
                     if name in getattr(self, "pressed", set())
                     else self.game.BUTTON)
            pygame.draw.rect(screen, color, rect, border_radius=12)
            pygame.draw.rect(screen, (255, 255, 255), rect, 2, border_radius=12)
            self.game.draw_arrow(screen, name, rect)
        self.game.draw_text(screen, "ESC: menu", self.game.small_font,
                            self.game.MUTED, (w // 2, h - 22))
