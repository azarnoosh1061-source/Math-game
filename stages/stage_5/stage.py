# -*- coding: utf-8 -*-
"""Stage 5: Set Laboratory - first exploration build."""

import pygame

from player.char import Player
from player.controller import PlayerController
from camera.camera import Camera

from stages.stage_5.lab_map import LabMap
from stages.stage_5.systems.collision import CollisionSystem


class SetLaboratoryStage:
    STAGE_NAME = "Set Laboratory"
    STAGE_DESCRIPTION = "Explore the sets laboratory"

    WORLD_W = 2400
    WORLD_H = 1600

    # Entrance is near the bottom-left doorway in the current lab artwork.
    PLAYER_SPAWN = (380, 1450)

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
        self.camera.snap_to(self.player, self.screen)

        self.menu_rect = pygame.Rect(0, 0, 1, 1)

    def open_menu(self):
        self.controller.reset()
        self.game.current_stage = None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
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

        old_x = self.player.x
        old_y = self.player.y

        # Player.update enforces the project's four-direction movement.
        self.player.update(
            dt,
            direction,
            (self.WORLD_W, self.WORLD_H)
        )

        # Reject movement when any sample point of the player's
        # collision footprint lands on a black pixel.
        if not self.collision.can_move_to(
            self.player.x,
            self.player.y
        ):
            self.player.x = old_x
            self.player.y = old_y

        self.camera.update(self.player, self.screen, dt)

    
    
    def draw(self, screen):
    
        self.screen = screen
    
        # 1. Background
        self.lab_map.draw(
            screen,
            self.camera
        )
    
        # 2. Player
        player_screen_pos = self.camera.world_to_screen(
            self.player.x,
            self.player.y
        )
    
        self.player.draw(
            screen,
            player_screen_pos
        )
    
        # 3. Foreground
        # Red pixels are always rendered above the player.
        self.lab_map.draw_foreground(
            screen,
            self.camera
        )
    
        # -------------------------------------------------
        # HUD
        # -------------------------------------------------
    
        title_rect = pygame.Rect(
            12,
            10,
            230,
            43
        )
    
        panel = pygame.Surface(
            title_rect.size,
            pygame.SRCALPHA
        )
    
        pygame.draw.rect(
            panel,
            (22, 42, 57, 205),
            panel.get_rect(),
            border_radius=12
        )
    
        screen.blit(
            panel,
            title_rect.topleft
        )
    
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
    
