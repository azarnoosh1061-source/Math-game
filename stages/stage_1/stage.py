# -*- coding: utf-8 -*-
"""Stage 1: Absolute value quiz. Shared rendering helpers come from Game."""

import random
import pygame


class AbsoluteValueStage:
    STAGE_NAME = "قدر مطلق"
    STAGE_DESCRIPTION = "پاسخ درستِ قدر مطلق هر عدد را پیدا کن"

    def __init__(self, game):
        self.game = game
        self.round_number = 1
        self.total_rounds = 10
        self.score = 0
        self.number = 0
        self.options = []
        self.option_rects = []
        self.feedback = ""
        self.feedback_color = self.game.INK
        self.wait_timer = 0.0
        self.finished = False
        self.make_question()

    def make_question(self):
        self.number = random.choice([n for n in range(-15, 16) if n != 0])
        answer = abs(self.number)
        choices = {answer}
        while len(choices) < 4:
            choices.add(random.randint(0, 15))
        self.options = list(choices)
        random.shuffle(self.options)
        self.feedback = ""
        self.wait_timer = 0.0

    def choose(self, value):
        if self.feedback or self.finished:
            return
        if value == abs(self.number):
            self.score += 1
            self.feedback = "درست است!"
            self.feedback_color = self.game.GOOD
        else:
            self.feedback = f"پاسخ درست: {abs(self.number)}"
            self.feedback_color = self.game.BAD
        self.wait_timer = 0.85

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.game.current_stage = None
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, value in self.option_rects:
                if rect.collidepoint(event.pos):
                    self.choose(value)
                    break
        if event.type == pygame.FINGERDOWN:
            pos = (int(event.x * self.game.screen.get_width()),
                   int(event.y * self.game.screen.get_height()))
            for rect, value in self.option_rects:
                if rect.collidepoint(pos):
                    self.choose(value)
                    break

    def update(self, dt):
        if self.feedback and not self.finished:
            self.wait_timer -= dt
            if self.wait_timer <= 0:
                if self.round_number >= self.total_rounds:
                    self.finished = True
                else:
                    self.round_number += 1
                    self.make_question()

    def draw(self, screen):
        screen.fill(self.game.BG)
        w, h = screen.get_size()
        self.game.draw_text(screen, "ABSOLUTE VALUE", self.game.title_font,
                            self.game.INK, (w // 2, 58))
        self.game.draw_text(
            screen,
            f"Question {self.round_number}/{self.total_rounds}     Score: {self.score}",
            self.game.small_font, self.game.MUTED, (w // 2, 105)
        )

        panel = pygame.Rect(max(20, w * 0.12), 135,
                            w - max(40, w * 0.24), h - 205)
        pygame.draw.rect(screen, self.game.PANEL, panel, border_radius=20)

        if self.finished:
            self.game.draw_text(screen, "ROUND COMPLETE", self.game.title_font,
                                self.game.GOOD, (w // 2, h // 2 - 35))
            self.game.draw_text(screen, f"Your score: {self.score} / {self.total_rounds}",
                                self.game.font, self.game.INK, (w // 2, h // 2 + 15))
            self.game.draw_text(screen, "Press ESC to return to menu",
                                self.game.small_font, self.game.MUTED,
                                (w // 2, h // 2 + 65))
            return

        self.game.draw_text(screen, f"What is | {self.number} | ?",
                            self.game.title_font, self.game.INK,
                            (w // 2, panel.y + 100))

        gap = 14
        button_w = min(150, (panel.w - 70 - gap * 3) // 4)
        button_h = 68
        total_w = button_w * 4 + gap * 3
        start_x = panel.centerx - total_w // 2
        y = panel.y + 175
        self.option_rects = []
        for index, value in enumerate(self.options):
            rect = pygame.Rect(start_x + index * (button_w + gap), y,
                               button_w, button_h)
            self.option_rects.append((rect, value))
            self.game.rounded_button(
                screen, rect, str(value), self.game.font, pygame.mouse.get_pos()
            )

        if self.feedback:
            self.game.draw_text(screen, self.feedback, self.game.font,
                                self.feedback_color, (w // 2, y + 115))
        self.game.draw_text(screen, "ESC: menu", self.game.small_font,
                            self.game.MUTED, (w // 2, h - 28))
