# -*- coding: utf-8 -*-
"""Stage 4: Absolute Value Hunt."""

import random

import pygame

from player.char import Player
from player.controller import PlayerController
from camera.camera import Camera

from .world import ChunkManager
from .mobs import MobManager


class AbsoluteValueHuntStage:
    STAGE_NAME = "Absolute Value Hunt"
    STAGE_DESCRIPTION = "Explore the map and catch number creatures"

    REQUIRED_STREAK = 2
    PLAYER_SPAWN = (260, 300)
    PLAYER_RADIUS = 23

    def __init__(self, game):
        self.game = game
        self.screen = game.screen

        self.player = Player(*self.PLAYER_SPAWN)
        self.controller = PlayerController(self.screen)
        self.camera = Camera(0, 0, infinite=True)
        self.chunk_manager = ChunkManager()
        self.mob_manager = MobManager(game)

        self.menu_rect = pygame.Rect(0, 0, 1, 1)
        self.restart_rect = pygame.Rect(0, 0, 1, 1)
        self.next_stage_rect = pygame.Rect(0, 0, 1, 1)

        self.score = 0
        self.streak = 0
        self.round_number = 1

        self.finished = False
        self.won = False

        self.feedback_timer = 0.0
        self.feedback = ""
        self.feedback_color = game.INK
        self.elapsed_time = 0.0

        self.target_number = 1
        self.correct_answer = 1
        self.used_absolute_values = set()

        self.chunk_manager.update(self.player.x, self.player.y)
        self.mob_manager.update_spawning(
            self.chunk_manager.chunks,
            self.player,
        )
        self.new_round()

        self.camera.snap_to(self.player, self.screen)

    # -----------------------------------------------------
    # General helpers
    # -----------------------------------------------------

    def show_feedback(self, message, color, duration=1.5):
        self.feedback = message
        self.feedback_color = color
        self.feedback_timer = duration

    def new_round(self):
        self.round_number = self.streak + 1

        values = sorted({
            mob["value"]
            for mob in self.mob_manager.mobs
            if mob["alive"]
            and mob["value"] > 0
            and mob["value"] not in self.used_absolute_values
        })

        if not values:
            self.correct_answer = None
            self.target_number = None
            self.mob_manager.preferred_value = None
            self.show_feedback(
                "WAITING FOR A NEW NUMBER...",
                self.game.INK,
                2.0,
            )
            return

        self.correct_answer = random.choice(values)
        self.target_number = random.choice(
            (-self.correct_answer, self.correct_answer)
        )
        self.mob_manager.preferred_value = self.correct_answer

        self.show_feedback(
            "Catch the positive mob matching the absolute value!",
            self.game.GOOD,
            2.0,
        )

    def collect_mob(self, mob):
        if self.finished:
            return

        if (
            self.correct_answer is not None
            and mob["value"] > 0
            and mob["value"] == self.correct_answer
        ):
            self.used_absolute_values.add(self.correct_answer)
            self.score += 100
            self.streak += 1

            self.show_feedback(
                "CORRECT! +100",
                self.game.GOOD,
                1.4,
            )

            if self.streak >= self.REQUIRED_STREAK:
                self.finished = True
                self.won = True
                return

            self.new_round()

        else:
            self.streak = 0
            self.show_feedback(
                "WRONG NUMBER! TRY AGAIN",
                self.game.BAD,
                1.8,
            )

    # -----------------------------------------------------
    # Player
    # -----------------------------------------------------

    def update_player(self, dt, direction):
        dx, dy = direction
        moving = abs(dx) > 0.001 or abs(dy) > 0.001

        if not moving:
            self.player.frame_index = 0
            self.player.animation_timer = 0.0
            return

        strength = min(1.0, (dx * dx + dy * dy) ** 0.5)

        if abs(dx) > abs(dy):
            dx = 1 if dx > 0 else -1
            dy = 0
            self.player.direction = "right" if dx > 0 else "left"
        else:
            dy = 1 if dy > 0 else -1
            dx = 0
            self.player.direction = "down" if dy > 0 else "up"

        self.player.x += dx * self.player.speed * strength * dt
        self.player.y += dy * self.player.speed * strength * dt

        self.player.animation_timer += dt

        while self.player.animation_timer >= self.player.animation_speed:
            self.player.animation_timer -= self.player.animation_speed
            self.player.frame_index = (self.player.frame_index + 1) % 6

    # -----------------------------------------------------
    # Navigation
    # -----------------------------------------------------

    def open_menu(self):
        self.controller.reset()
        self.game.current_stage = None

    def restart(self):
        self.controller.reset()
        self.__init__(self.game)

    def open_next_stage(self):
        self.controller.reset()

        stages = self.game.stages

        try:
            current_index = next(
                index
                for index, stage_class in enumerate(stages)
                if stage_class is type(self)
            )

            next_index = current_index + 1

            if next_index < len(stages):
                self.game.open_stage(stages[next_index])
            else:
                self.open_menu()

        except StopIteration:
            self.open_menu()

    # -----------------------------------------------------
    # Events
    # -----------------------------------------------------

    def handle_result_click(self, pos):
        if self.restart_rect.collidepoint(pos):
            self.restart()
            return True

        if self.next_stage_rect.collidepoint(pos):
            self.open_next_stage()
            return True

        if self.menu_rect.collidepoint(pos):
            self.open_menu()
            return True

        return False

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.open_menu()
                return

            if self.finished:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.restart()
                return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.finished:
                self.handle_result_click(event.pos)
                return

            if self.menu_rect.collidepoint(event.pos):
                self.open_menu()
                return

        elif event.type == pygame.FINGERDOWN:
            pos = (
                int(event.x * self.screen.get_width()),
                int(event.y * self.screen.get_height()),
            )

            if self.finished:
                self.handle_result_click(pos)
                return

            if self.menu_rect.collidepoint(pos):
                self.open_menu()
                return

        if not self.finished:
            self.controller.handle_event(event)

    # -----------------------------------------------------
    # Main update
    # -----------------------------------------------------

    def update(self, dt):
        self.screen = self.game.screen

        if self.finished:
            return

        self.elapsed_time += dt
        self.feedback_timer = max(0.0, self.feedback_timer - dt)

        self.controller.update_screen(self.screen)
        direction = self.controller.get_direction()
        self.update_player(dt, direction)

        self.chunk_manager.update(self.player.x, self.player.y)

        loaded_chunks = self.chunk_manager.chunks

        self.mob_manager.update_spawning(
            loaded_chunks,
            self.player,
        )

        self.mob_manager.update(
            loaded_chunks,
            self.player,
            dt,
        )

        if self.correct_answer is None:
            self.new_round()

        if self.correct_answer is not None:
            collected = self.mob_manager.collect_near_player(
                self.player,
                self.PLAYER_RADIUS,
            )

            for mob in collected:
                self.collect_mob(mob)

                if self.finished:
                    return

        self.camera.update(self.player, self.screen, dt)

    # -----------------------------------------------------
    # Drawing
    # -----------------------------------------------------

    def draw_panel(self, screen, rect, color=(27, 43, 55, 225)):
        panel = pygame.Surface(
            (rect.w, rect.h),
            pygame.SRCALPHA,
        )

        pygame.draw.rect(
            panel,
            color,
            panel.get_rect(),
            border_radius=14,
        )

        screen.blit(panel, rect.topleft)

    def draw_hud(self, screen):
        w, h = screen.get_size()

        top = pygame.Rect(12, 10, w - 24, 94)
        self.draw_panel(screen, top)

        self.game.draw_text(
            screen,
            "FIND THE ABSOLUTE VALUE",
            self.game.small_font,
            (190, 210, 220),
            (top.x + 145, top.y + 21),
        )

        target_text = (
            f"| {self.target_number} | = ?"
            if self.target_number is not None
            else "WAITING..."
        )

        self.game.draw_text(
            screen,
            target_text,
            self.game.title_font,
            (255, 224, 120),
            (top.x + 145, top.y + 62),
        )

        self.game.draw_text(
            screen,
            f"STREAK: {self.streak}/{self.REQUIRED_STREAK}",
            self.game.small_font,
            (255, 255, 255),
            (w - 190, top.y + 25),
        )

        self.game.draw_text(
            screen,
            f"SCORE: {self.score}",
            self.game.small_font,
            (255, 225, 130),
            (w - 190, top.y + 55),
        )

        self.menu_rect = pygame.Rect(w - 106, h - 66, 94, 50)

        self.game.rounded_button(
            screen,
            self.menu_rect,
            "MENU",
            self.game.small_font,
            pygame.mouse.get_pos(),
            active=False,
        )

        if self.feedback_timer > 0 and self.feedback:
            box = pygame.Rect(w // 2 - 180, 118, 360, 42)
            self.draw_panel(screen, box)

            self.game.draw_text(
                screen,
                self.feedback,
                self.game.small_font,
                self.feedback_color,
                box.center,
            )

    def draw_result(self, screen):
        w, h = screen.get_size()

        overlay = pygame.Surface(
            (w, h),
            pygame.SRCALPHA,
        )

        overlay.fill((12, 20, 28, 205))
        screen.blit(overlay, (0, 0))

        panel_width = min(440, w - 30)
        panel_height = 300

        panel = pygame.Rect(
            (w - panel_width) // 2,
            (h - panel_height) // 2,
            panel_width,
            panel_height,
        )

        pygame.draw.rect(
            screen,
            (36, 54, 68),
            panel,
            border_radius=22,
        )

        pygame.draw.rect(
            screen,
            (230, 230, 230),
            panel,
            2,
            border_radius=22,
        )

        self.game.draw_text(
            screen,
            "YOU WIN!",
            self.game.title_font,
            (120, 230, 160),
            (panel.centerx, panel.y + 48),
        )

        self.game.draw_text(
            screen,
            f"FINAL SCORE: {self.score}",
            self.game.font,
            (255, 255, 255),
            (panel.centerx, panel.y + 105),
        )

        self.game.draw_text(
            screen,
            f"BEST STREAK: {self.streak}",
            self.game.small_font,
            (210, 220, 230),
            (panel.centerx, panel.y + 140),
        )

        # Three result buttons
        button_gap = 7
        side_padding = 16
        button_width = (
            panel.w - (side_padding * 2) - (button_gap * 2)
        ) // 3

        button_height = 43
        button_y = panel.bottom - 62

        self.restart_rect = pygame.Rect(
            panel.x + side_padding,
            button_y,
            button_width,
            button_height,
        )

        self.next_stage_rect = pygame.Rect(
            self.restart_rect.right + button_gap,
            button_y,
            button_width,
            button_height,
        )

        self.menu_rect = pygame.Rect(
            self.next_stage_rect.right + button_gap,
            button_y,
            button_width,
            button_height,
        )

        button_font = pygame.font.Font(
            None,
            max(15, min(21, int(button_width * 0.21))),
        )

        mouse_pos = pygame.mouse.get_pos()

        self.game.rounded_button(
            screen,
            self.restart_rect,
            "PLAY AGAIN",
            button_font,
            mouse_pos,
            active=True,
        )

        self.game.rounded_button(
            screen,
            self.next_stage_rect,
            "NEXT STAGE",
            button_font,
            mouse_pos,
            active=True,
        )

        self.game.rounded_button(
            screen,
            self.menu_rect,
            "MENU",
            button_font,
            mouse_pos,
            active=False,
        )

    def draw(self, screen):
        self.screen = screen

        self.chunk_manager.draw(
            screen,
            self.camera,
        )

        self.mob_manager.draw(
            screen,
            self.camera,
            self.chunk_manager.chunks,
            self.elapsed_time,
        )

        px, py = self.camera.world_to_screen(
            self.player.x,
            self.player.y,
        )

        self.player.draw(screen, (px, py))

        self.draw_hud(screen)

        if not self.finished:
            self.controller.draw(screen)
        else:
            self.draw_result(screen)
