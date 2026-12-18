
# -*- coding: utf-8 -*-
"""
Stage 4: Absolute Value Hunt

Player, controller and camera are independent systems.
This stage only manages its own gameplay.
"""

import math
import random
import pygame

from player.char import Player
from player.controller import PlayerController
from camera.camera import Camera


class AbsoluteValueHuntStage:

    STAGE_NAME = "Absolute Value Hunt"
    STAGE_DESCRIPTION = "Explore the map, find numbers and avoid enemies"

    # ---------------------------------------------------------
    # Configuration
    # ---------------------------------------------------------

    WORLD_W = 2400
    WORLD_H = 1600

    REQUIRED_STREAK = 5
    STARTING_LIVES = 3

    PLAYER_SPAWN = (260, 300)

    TOKEN_COUNT = 13
    ENEMY_COUNT = 5

    PLAYER_RADIUS = 23
    TOKEN_RADIUS = 25
    ENEMY_RADIUS = 24

    # ---------------------------------------------------------
    # Initialization
    # ---------------------------------------------------------

    def __init__(self, game):

        self.game = game
        self.screen = game.screen

        # Independent player system
        self.player = Player(
            self.PLAYER_SPAWN[0],
            self.PLAYER_SPAWN[1]
        )

        # Independent input system
        self.controller = PlayerController(
            self.screen
        )

        # Independent camera system
        self.camera = Camera(
            self.WORLD_W,
            self.WORLD_H
        )

        self.menu_rect = pygame.Rect(
            0, 0, 1, 1
        )

        self.restart_rect = pygame.Rect(
            0, 0, 1, 1
        )

        self.lives = self.STARTING_LIVES

        self.score = 0
        self.streak = 0

        self.round_number = 1

        self.finished = False
        self.won = False

        self.damage_timer = 0
        self.feedback_timer = 0

        self.feedback = ""
        self.feedback_color = game.INK

        self.elapsed_time = 0

        self.tokens = []
        self.enemies = []
        self.decorations = []

        self.target_number = 0
        self.correct_answer = 0

        self.generate_decorations()
        self.generate_enemies()
        self.new_round()

        # Initial camera position
        self.camera.snap_to(
            self.player,
            self.screen
        )

    # ---------------------------------------------------------
    # Utility
    # ---------------------------------------------------------

    @staticmethod
    def distance(x1, y1, x2, y2):

        return math.hypot(
            x2 - x1,
            y2 - y1
        )

    @staticmethod
    def clamp(value, minimum, maximum):

        return max(
            minimum,
            min(maximum, value)
        )

    def show_feedback(
        self,
        message,
        color,
        duration=1.5
    ):

        self.feedback = message
        self.feedback_color = color
        self.feedback_timer = duration

    def random_world_position(
        self,
        minimum_distance=180
    ):

        for _ in range(150):

            x = random.randint(
                100,
                self.WORLD_W - 100
            )

            y = random.randint(
                150,
                self.WORLD_H - 100
            )

            if self.distance(
                x,
                y,
                self.PLAYER_SPAWN[0],
                self.PLAYER_SPAWN[1]
            ) < minimum_distance:

                continue

            return x, y

        return (
            random.randint(200, self.WORLD_W - 200),
            random.randint(200, self.WORLD_H - 200)
        )

    # ---------------------------------------------------------
    # World generation
    # ---------------------------------------------------------

    def generate_decorations(self):

        random.seed(4182)

        for _ in range(180):

            x = random.randint(
                30,
                self.WORLD_W - 30
            )

            y = random.randint(
                120,
                self.WORLD_H - 30
            )

            kind = random.choice(
                ("grass", "stone", "flower")
            )

            self.decorations.append({
                "x": x,
                "y": y,
                "kind": kind,
                "size": random.randint(3, 8)
            })

        random.seed()

    def generate_enemies(self):

        self.enemies.clear()

        for _ in range(self.ENEMY_COUNT):

            x, y = self.random_world_position(400)

            self.enemies.append({

                "x": float(x),
                "y": float(y),

                "home_x": float(x),
                "home_y": float(y),

                "angle": random.random() * math.tau,

                "speed": random.randint(75, 105),

                "phase": random.random() * math.tau,

                "alert": False,

                "hit_flash": 0
            })

    # ---------------------------------------------------------
    # Absolute value rounds
    # ---------------------------------------------------------

    def new_round(self):

        self.round_number = self.streak + 1

        self.target_number = random.choice(
            [
                n
                for n in range(-9, 10)
                if n != 0
            ]
        )

        self.correct_answer = abs(
            self.target_number
        )

        candidates = {
            self.correct_answer
        }

        candidates.add(
            -self.correct_answer
        )

        while len(candidates) < self.TOKEN_COUNT:

            candidates.add(
                random.randint(-12, 12)
            )

        values = list(candidates)

        random.shuffle(values)

        self.tokens.clear()

        positions = []

        for value in values:

            for _ in range(100):

                x, y = self.random_world_position(350)

                if all(
                    self.distance(
                        x, y, px, py
                    ) > 125
                    for px, py in positions
                ):

                    positions.append((x, y))
                    break

            self.tokens.append({

                "x": float(x),
                "y": float(y),

                "value": value,

                "phase": random.random() * math.tau,

                "alive": True
            })

        self.show_feedback(
            "Find the correct number!",
            self.game.GOOD,
            2.0
        )

    def collect_token(self, token):

        if not token["alive"] or self.finished:
            return

        token["alive"] = False

        if token["value"] == self.correct_answer:

            self.score += 100
            self.streak += 1

            self.show_feedback(
                "CORRECT! +100",
                self.game.GOOD,
                1.4
            )

            if self.streak >= self.REQUIRED_STREAK:

                self.finished = True
                self.won = True

                return

            self.new_round()

        else:

            self.lives -= 1
            self.streak = 0

            self.show_feedback(
                "WRONG NUMBER! -1 LIFE",
                self.game.BAD,
                1.8
            )

            if self.lives <= 0:

                self.finished = True
                self.won = False

    # ---------------------------------------------------------
    # Input and navigation
    # ---------------------------------------------------------

    def open_menu(self):

        self.controller.reset()

        self.game.current_stage = None

    def restart(self):

        self.controller.reset()

        self.__init__(self.game)

    def handle_event(self, event):

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:

                self.open_menu()
                return

            if self.finished:

                if event.key in (
                    pygame.K_RETURN,
                    pygame.K_SPACE
                ):

                    self.restart()

                return

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
        ):

            if self.menu_rect.collidepoint(event.pos):

                self.open_menu()
                return

            if self.finished:

                if self.restart_rect.collidepoint(event.pos):
                    self.restart()

                return

        elif event.type == pygame.FINGERDOWN:

            pos = (
                int(event.x * self.screen.get_width()),
                int(event.y * self.screen.get_height())
            )

            if self.menu_rect.collidepoint(pos):

                self.open_menu()
                return

            if self.finished:

                if self.restart_rect.collidepoint(pos):
                    self.restart()

                return

        # Input is delegated to the shared controller.
        if not self.finished:

            self.controller.handle_event(event)

    # ---------------------------------------------------------
    # Enemy AI
    # ---------------------------------------------------------

    def update_enemies(self, dt):

        for enemy in self.enemies:

            enemy["phase"] += dt

            enemy["hit_flash"] = max(
                0,
                enemy["hit_flash"] - dt
            )

            dx = self.player.x - enemy["x"]
            dy = self.player.y - enemy["y"]

            distance = math.hypot(dx, dy)

            if distance < 330:

                enemy["alert"] = True

            elif distance > 470:

                enemy["alert"] = False

            if enemy["alert"] and distance > 1:

                direction_x = dx / distance
                direction_y = dy / distance

                speed = enemy["speed"] * 1.18

                enemy["x"] += (
                    direction_x * speed * dt
                )

                enemy["y"] += (
                    direction_y * speed * dt
                )

            else:

                angle = (
                    enemy["phase"] * 0.75
                    + enemy["angle"]
                )

                enemy["x"] += (
                    math.cos(angle)
                    * enemy["speed"]
                    * 0.35
                    * dt
                )

                enemy["y"] += (
                    math.sin(angle)
                    * enemy["speed"]
                    * 0.35
                    * dt
                )

                enemy["x"] = self.clamp(
                    enemy["x"],
                    enemy["home_x"] - 150,
                    enemy["home_x"] + 150
                )

                enemy["y"] = self.clamp(
                    enemy["y"],
                    enemy["home_y"] - 150,
                    enemy["home_y"] + 150
                )

    def check_enemy_collision(self):

        if self.damage_timer > 0 or self.finished:
            return

        for enemy in self.enemies:

            distance = self.distance(
                self.player.x,
                self.player.y,
                enemy["x"],
                enemy["y"]
            )

            if distance < (
                self.PLAYER_RADIUS + self.ENEMY_RADIUS
            ):

                self.lives -= 1
                self.streak = 0

                self.damage_timer = 1.5

                enemy["hit_flash"] = 0.3

                # Knockback
                dx = self.player.x - enemy["x"]
                dy = self.player.y - enemy["y"]

                length = max(
                    1,
                    math.hypot(dx, dy)
                )

                self.player.x += dx / length * 85
                self.player.y += dy / length * 85

                self.player.x = self.clamp(
                    self.player.x,
                    60,
                    self.WORLD_W - 60
                )

                self.player.y = self.clamp(
                    self.player.y,
                    140,
                    self.WORLD_H - 60
                )

                self.show_feedback(
                    "AN ENEMY CAUGHT YOU! -1 LIFE",
                    self.game.BAD,
                    1.8
                )

                if self.lives <= 0:

                    self.finished = True
                    self.won = False

                break

    # ---------------------------------------------------------
    # Game update
    # ---------------------------------------------------------

    def update(self, dt):

        self.screen = self.game.screen

        if self.finished:
            return

        self.elapsed_time += dt

        self.damage_timer = max(
            0,
            self.damage_timer - dt
        )

        self.feedback_timer = max(
            0,
            self.feedback_timer - dt
        )

        # Update controller layout.
        self.controller.update_screen(
            self.screen
        )

        # Read movement input.
        direction = self.controller.get_direction()

        # Update player.
        self.player.update(
            dt,
            direction,
            (self.WORLD_W, self.WORLD_H)
        )

        # Update enemies.
        self.update_enemies(dt)

        self.check_enemy_collision()

        if self.finished:
            return

        # Collect tokens.
        for token in self.tokens:

            if not token["alive"]:
                continue

            distance = self.distance(
                self.player.x,
                self.player.y,
                token["x"],
                token["y"]
            )

            if distance < (
                self.PLAYER_RADIUS + self.TOKEN_RADIUS
            ):

                self.collect_token(token)

                if self.finished:
                    return

        # Update shared camera.
        self.camera.update(
            self.player,
            self.screen,
            dt
        )

    # ---------------------------------------------------------
    # Drawing helpers
    # ---------------------------------------------------------

    def draw_world_background(self, screen):

        screen.fill((48, 91, 67))

        tile_size = 100

        start_x = (
            int(self.camera.x // tile_size)
            * tile_size
        )

        start_y = (
            int(self.camera.y // tile_size)
            * tile_size
        )

        end_x = (
            self.camera.x
            + screen.get_width()
            + tile_size
        )

        end_y = (
            self.camera.y
            + screen.get_height()
            + tile_size
        )

        colors = (
            (54, 100, 72),
            (50, 94, 68),
            (57, 103, 74)
        )

        for world_y in range(
            start_y,
            int(end_y),
            tile_size
        ):

            for world_x in range(
                start_x,
                int(end_x),
                tile_size
            ):

                sx, sy = self.camera.world_to_screen(
                    world_x,
                    world_y
                )

                variation = (
                    (world_x // tile_size * 13)
                    + (world_y // tile_size * 7)
                ) % 3

                pygame.draw.rect(
                    screen,
                    colors[variation],
                    (sx, sy, tile_size, tile_size)
                )

                pygame.draw.rect(
                    screen,
                    (45, 84, 61),
                    (sx, sy, tile_size, tile_size),
                    1
                )

        # Decorations
        for decoration in self.decorations:

            x = decoration["x"]
            y = decoration["y"]

            if not (
                self.camera.x - 20 <= x <= end_x
                and self.camera.y - 20 <= y <= end_y
            ):
                continue

            sx, sy = self.camera.world_to_screen(
                x,
                y
            )

            size = decoration["size"]

            if decoration["kind"] == "grass":

                pygame.draw.line(
                    screen,
                    (106, 143, 89),
                    (sx, sy),
                    (sx + size, sy - size),
                    2
                )

            elif decoration["kind"] == "stone":

                pygame.draw.circle(
                    screen,
                    (112, 124, 112),
                    (sx, sy),
                    size
                )

            else:

                pygame.draw.circle(
                    screen,
                    (205, 190, 130),
                    (sx, sy),
                    max(2, size // 2)
                )

    # ---------------------------------------------------------
    # Token drawing
    # ---------------------------------------------------------

    def draw_token(self, screen, token):

        if not token["alive"]:
            return

        x, y = self.camera.world_to_screen(
            token["x"],
            token["y"]
        )

        phase = (
            self.elapsed_time * 3
            + token["phase"]
        )

        y += int(math.sin(phase) * 4)

        radius = self.TOKEN_RADIUS

        # Shadow
        pygame.draw.ellipse(
            screen,
            (32, 54, 39),
            (x - 19, y + 19, 38, 10)
        )

        # Glow
        glow = pygame.Surface(
            (radius * 4, radius * 4),
            pygame.SRCALPHA
        )

        pygame.draw.circle(
            glow,
            (255, 220, 100, 35),
            (radius * 2, radius * 2),
            radius * 2
        )

        screen.blit(
            glow,
            (
                x - radius * 2,
                y - radius * 2
            )
        )

        # Token body
        pygame.draw.circle(
            screen,
            (244, 202, 92),
            (x, y),
            radius
        )

        pygame.draw.circle(
            screen,
            (255, 238, 170),
            (x, y),
            radius,
            3
        )

        pygame.draw.circle(
            screen,
            (183, 133, 52),
            (x, y),
            radius - 5,
            2
        )

        self.game.draw_text(
            screen,
            str(token["value"]),
            self.game.small_font,
            (55, 53, 42),
            (x, y)
        )

    # ---------------------------------------------------------
    # Enemy drawing
    # ---------------------------------------------------------

    def draw_enemy(self, screen, enemy):

        x, y = self.camera.world_to_screen(
            enemy["x"],
            enemy["y"]
        )

        radius = self.ENEMY_RADIUS

        # Shadow
        pygame.draw.ellipse(
            screen,
            (30, 48, 39),
            (x - 20, y + 16, 40, 12)
        )

        body_color = (
            (255, 130, 110)
            if enemy["alert"]
            else (170, 72, 83)
        )

        if enemy["hit_flash"] > 0:

            body_color = (255, 230, 220)

        pygame.draw.circle(
            screen,
            body_color,
            (x, y),
            radius
        )

        pygame.draw.circle(
            screen,
            (91, 43, 58),
            (x, y),
            radius,
            3
        )

        # Eyes
        pygame.draw.circle(
            screen,
            (255, 255, 255),
            (x - 8, y - 5),
            6
        )

        pygame.draw.circle(
            screen,
            (255, 255, 255),
            (x + 8, y - 5),
            6
        )

        pygame.draw.circle(
            screen,
            (35, 35, 45),
            (x - 7, y - 5),
            3
        )

        pygame.draw.circle(
            screen,
            (35, 35, 45),
            (x + 9, y - 5),
            3
        )

        if enemy["alert"]:

            pygame.draw.circle(
                screen,
                (255, 80, 80),
                (x, y - 36),
                5
            )

    # ---------------------------------------------------------
    # HUD
    # ---------------------------------------------------------

    def draw_panel(
        self,
        screen,
        rect,
        color=(27, 43, 55, 225)
    ):

        panel = pygame.Surface(
            (rect.w, rect.h),
            pygame.SRCALPHA
        )

        pygame.draw.rect(
            panel,
            color,
            panel.get_rect(),
            border_radius=14
        )

        screen.blit(
            panel,
            rect.topleft
        )

    def draw_hud(self, screen):

        w, h = screen.get_size()

        top = pygame.Rect(
            12,
            10,
            w - 24,
            94
        )

        self.draw_panel(screen, top)

        # Target
        self.game.draw_text(
            screen,
            "FIND THE ABSOLUTE VALUE",
            self.game.small_font,
            (190, 210, 220),
            (top.x + 145, top.y + 21)
        )

        self.game.draw_text(
            screen,
            f"| {self.target_number} | = ?",
            self.game.title_font,
            (255, 224, 120),
            (top.x + 145, top.y + 62)
        )

        # Progress
        self.game.draw_text(
            screen,
            f"STREAK: {self.streak}/{self.REQUIRED_STREAK}",
            self.game.small_font,
            (255, 255, 255),
            (w - 190, top.y + 25)
        )

        self.game.draw_text(
            screen,
            f"SCORE: {self.score}",
            self.game.small_font,
            (255, 225, 130),
            (w - 190, top.y + 55)
        )

        # Lives
        joystick = self.controller.joystick

        lives_x = (
            joystick.center[0]
            + joystick.radius
            + 35
        )

        lives_y = h - 48

        self.game.draw_text(
            screen,
            "LIVES",
            self.game.small_font,
            (220, 220, 220),
            (lives_x, lives_y - 27)
        )

        for i in range(self.STARTING_LIVES):

            color = (
                (220, 75, 85)
                if i < self.lives
                else (83, 91, 91)
            )

            x = lives_x - 31 + i * 31
            y = lives_y

            pygame.draw.circle(
                screen,
                color,
                (x, y),
                11
            )

            pygame.draw.circle(
                screen,
                (255, 255, 255),
                (x, y),
                11,
                2
            )

        # Menu button
        self.menu_rect = pygame.Rect(
            w - 106,
            h - 66,
            94,
            50
        )

        self.game.rounded_button(
            screen,
            self.menu_rect,
            "MENU",
            self.game.small_font,
            pygame.mouse.get_pos(),
            active=False
        )

        # Feedback
        if (
            self.feedback_timer > 0
            and self.feedback
        ):

            box = pygame.Rect(
                w // 2 - 180,
                118,
                360,
                42
            )

            self.draw_panel(screen, box)

            self.game.draw_text(
                screen,
                self.feedback,
                self.game.small_font,
                self.feedback_color,
                box.center
            )

    # ---------------------------------------------------------
    # Result screen
    # ---------------------------------------------------------

    def draw_result(self, screen):

        w, h = screen.get_size()

        overlay = pygame.Surface(
            (w, h),
            pygame.SRCALPHA
        )

        overlay.fill(
            (12, 20, 28, 205)
        )

        screen.blit(
            overlay,
            (0, 0)
        )

        panel = pygame.Rect(
            w // 2 - min(220, w // 2 - 15),
            h // 2 - 140,
            min(440, w - 30),
            280
        )

        pygame.draw.rect(
            screen,
            (36, 54, 68),
            panel,
            border_radius=22
        )

        pygame.draw.rect(
            screen,
            (230, 230, 230),
            panel,
            2,
            border_radius=22
        )

        title = (
            "YOU WIN!"
            if self.won
            else "GAME OVER"
        )

        color = (
            (120, 230, 160)
            if self.won
            else (255, 130, 130)
        )

        self.game.draw_text(
            screen,
            title,
            self.game.title_font,
            color,
            (panel.centerx, panel.y + 55)
        )

        self.game.draw_text(
            screen,
            f"FINAL SCORE: {self.score}",
            self.game.font,
            (255, 255, 255),
            (panel.centerx, panel.y + 115)
        )

        self.game.draw_text(
            screen,
            f"BEST STREAK: {self.streak}",
            self.game.small_font,
            (210, 220, 230),
            (panel.centerx, panel.y + 150)
        )

        self.restart_rect = pygame.Rect(
            panel.centerx - 95,
            panel.bottom - 65,
            190,
            43
        )

        self.game.rounded_button(
            screen,
            self.restart_rect,
            "PLAY AGAIN",
            self.game.small_font,
            pygame.mouse.get_pos(),
            active=True
        )

        self.game.draw_text(
            screen,
            "Or press MENU to return",
            self.game.small_font,
            (190, 200, 210),
            (panel.centerx, panel.bottom + 22)
        )

    # ---------------------------------------------------------
    # Main draw
    # ---------------------------------------------------------

    def draw(self, screen):

        self.screen = screen

        # World
        self.draw_world_background(screen)

        # Tokens
        for token in self.tokens:

            self.draw_token(
                screen,
                token
            )

        # Enemies
        for enemy in self.enemies:

            self.draw_enemy(
                screen,
                enemy
            )

        # Player
        px, py = self.camera.world_to_screen(
            self.player.x,
            self.player.y
        )

        if (
            self.damage_timer <= 0
            or int(self.damage_timer * 10) % 2 == 0
        ):

            self.player.draw(
                screen,
                (px, py)
            )

        # HUD
        self.draw_hud(screen)

        # Shared joystick
        if not self.finished:

            self.controller.draw(screen)

        # Result
        if self.finished:

            self.draw_result(screen)
