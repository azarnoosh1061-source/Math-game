# -*- coding: utf-8 -*-
"""Stage 5: Set Theory Laboratory — exploration prototype."""

import pygame

from player.char import Player
from player.controller import PlayerController
from camera.camera import Camera

from .lab_map import LabMap
from .systems.collision import CollisionSystem


class SetLaboratoryStage:
    STAGE_NAME = "Set Theory Laboratory"
    STAGE_DESCRIPTION = "Explore the sets laboratory"

    WORLD_W = 2400
    WORLD_H = 1600

    # World coordinates; keep this point on a white pixel in collision_map.png.
    PLAYER_SPAWN = (350, 1450)

    # Approximate feet/body footprint used for collision sampling.
    PLAYER_HALF_WIDTH = 17
    PLAYER_HALF_HEIGHT = 13

    def __init__(self, game):
        self.game = game
        self.screen = game.screen

        self.lab_map = LabMap((self.WORLD_W, self.WORLD_H))
        self.collision = CollisionSystem(
            self.lab_map,
            self.PLAYER_HALF_WIDTH,
            self.PLAYER_HALF_HEIGHT
        )

        self.player = Player(*self.PLAYER_SPAWN)
        self.controller = PlayerController(self.screen)
        self.camera = Camera(self.WORLD_W, self.WORLD_H)

        self.menu_rect = pygame.Rect(0, 0, 1, 1)

        # If the configured spawn is blocked, fail clearly instead of
        # silently starting the player inside furniture or a wall.
        if not self.collision.can_move_to(*self.PLAYER_SPAWN):
            raise ValueError(
                "PLAYER_SPAWN is blocked by collision_map.png. "
                "Move PLAYER_SPAWN onto a white area."
            )

        self.camera.snap_to(self.player, self.screen)

    def open_menu(self):
        self.controller.reset()
        self.game.current_stage = None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.open_menu()
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.menu_rect.collidepoint(event.pos):
                self.open_menu()
                return

        elif event.type == pygame.FINGERDOWN:
            pos = (
                int(event.x * self.screen.get_width()),
                int(event.y * self.screen.get_height())
            )
            if self.menu_rect.collidepoint(pos):
                self.open_menu()
                return

        self.controller.handle_event(event)

    def update(self, dt):
        self.screen = self.game.screen
        self.controller.update_screen(self.screen)

        direction = self.controller.get_direction()
        old_x, old_y = self.player.x, self.player.y

        self.player.update(
            dt,
            direction,
            (self.WORLD_W, self.WORLD_H)
        )

        # The player currently moves on one cardinal axis at a time.
        # Restore the previous position if the proposed footprint hits black.
        if not self.collision.can_move_to(self.player.x, self.player.y):
            self.player.x = old_x
            self.player.y = old_y

        self.camera.update(self.player, self.screen, dt)

    def draw(self, screen):
        self.screen = screen
        self.lab_map.draw(screen, self.camera)

        player_screen_pos = self.camera.world_to_screen(
            self.player.x,
            self.player.y
        )
        self.player.draw(screen, player_screen_pos)

        title_rect = pygame.Rect(12, 10, 230, 43)
        panel = pygame.Surface(title_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(
            panel,
            (22, 42, 57, 205),
            panel.get_rect(),
            border_radius=12
        )
        screen.blit(panel, title_rect.topleft)

        self.game.draw_text(
            screen,
            "SET LABORATORY",
            self.game.small_font,
            (245, 250, 255),
            title_rect.center
        )

        self.menu_rect = pygame.Rect(
            screen.get_width() - 106,
            screen.get_height() - 66,
            94,
            50
        )
        self.game.rounded_button(
            screen,
            self.menu_rect,
            "MENU",
            self.game.small_font,
            pygame.mouse.get_pos()
        )

        self.controller.draw(screen)
