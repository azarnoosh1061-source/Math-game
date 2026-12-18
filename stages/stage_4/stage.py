
# -*- coding: utf-8 -*-
"""
Stage 4: Absolute Value Hunt
A top-down exploration game for Pygame.
Compatible with the project's existing Player and Game interface.
"""

import math
import random
import pygame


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

        self.player = game.Player(
            self.PLAYER_SPAWN[0],
            self.PLAYER_SPAWN[1]
        )

        self.camera_x = 0
        self.camera_y = 0

        self.pressed = set()

        # Analog joystick state (mouse + Android touch).
        self.joystick_radius = 55
        self.joystick_center = (85, 0)
        self.joystick_x = 0.0
        self.joystick_y = 0.0
        self.joystick_strength = 0.0
        self.joystick_finger = None
        self.joystick_mouse_active = False
        self.update_joystick_layout()

        self.menu_rect = pygame.Rect(0, 0, 1, 1)
        self.restart_rect = pygame.Rect(0, 0, 1, 1)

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

        self.update_camera(dt)

    # ---------------------------------------------------------
    # Utility
    # ---------------------------------------------------------

    @staticmethod
    def distance(x1, y1, x2, y2):
        return math.hypot(x2 - x1, y2 - y1)

    @staticmethod
    def clamp(value, minimum, maximum):
        return max(minimum, min(maximum, value))

    def show_feedback(self, message, color, duration=1.5):
        self.feedback = message
        self.feedback_color = color
        self.feedback_timer = duration

    def random_world_position(self, minimum_distance=180):
        for _ in range(150):
            x = random.randint(100, self.WORLD_W - 100)
            y = random.randint(150, self.WORLD_H - 100)

            if self.distance(
                x, y,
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
            x = random.randint(30, self.WORLD_W - 30)
            y = random.randint(120, self.WORLD_H - 30)

            kind = random.choice(("grass", "stone", "flower"))

            self.decorations.append({
                "x": x,
                "y": y,
                "kind": kind,
                "size": random.randint(3, 8)
            })

        random.seed()

    def generate_enemies(self):
        self.enemies.clear()

        for i in range(self.ENEMY_COUNT):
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

        # The target is a signed integer.
        self.target_number = random.choice(
            [n for n in range(-9, 10) if n != 0]
        )

        self.correct_answer = abs(self.target_number)

        candidates = {self.correct_answer}

        # Include the opposite signed number as a distractor.
        candidates.add(-self.correct_answer)

        while len(candidates) < self.TOKEN_COUNT:
            candidates.add(random.randint(-12, 12))

        values = list(candidates)
        random.shuffle(values)

        self.tokens.clear()

        positions = []

        for value in values:
            for _ in range(100):
                x, y = self.random_world_position(350)

                if all(
                    self.distance(x, y, px, py) > 125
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
                return

            # The target stays the same.
            # The player can still search for its correct value.

    # ---------------------------------------------------------
    # Camera
    # ---------------------------------------------------------

    def update_camera(self, dt=0.0):
        w, h = self.game.screen.get_size()

        target_x = self.player.x - w / 2
        target_y = self.player.y - h / 2

        target_x = self.clamp(
            target_x,
            0,
            max(0, self.WORLD_W - w)
        )

        target_y = self.clamp(
            target_y,
            0,
            max(0, self.WORLD_H - h)
        )

        smoothing = 1.0 - math.exp(-8.0 * dt)

        self.camera_x += (target_x - self.camera_x) * smoothing
        self.camera_y += (target_y - self.camera_y) * smoothing

    def world_to_screen(self, x, y):
        return (
            int(x - self.camera_x),
            int(y - self.camera_y)
        )

    # ---------------------------------------------------------
    # Input
    # ---------------------------------------------------------

    def open_menu(self):
        self.game.current_stage = None

    def restart(self):
        self.__init__(self.game)

    def update_joystick_layout(self):
        w, h = self.game.screen.get_size()
        self.joystick_radius = max(40, min(58, int(min(w, h) * 0.095)))
        margin = max(18, int(min(w, h) * 0.035))
        self.joystick_center = (
            margin + self.joystick_radius,
            h - margin - self.joystick_radius
        )

    def reset_joystick(self):
        self.joystick_finger = None
        self.joystick_mouse_active = False
        self.joystick_x = 0.0
        self.joystick_y = 0.0
        self.joystick_strength = 0.0

    def joystick_contains(self, position):
        cx, cy = self.joystick_center
        return self.distance(position[0], position[1], cx, cy) <= self.joystick_radius * 1.65

    def update_joystick(self, position):
        cx, cy = self.joystick_center
        dx = position[0] - cx
        dy = position[1] - cy
        distance = math.hypot(dx, dy)

        if distance <= 0:
            self.joystick_x = 0.0
            self.joystick_y = 0.0
            self.joystick_strength = 0.0
            return

        self.joystick_x = dx / distance
        self.joystick_y = dy / distance

        normalized = min(distance / self.joystick_radius, 1.0)
        deadzone = 0.13
        self.joystick_strength = (
            0.0 if normalized < deadzone
            else (normalized - deadzone) / (1.0 - deadzone)
        )

    def joystick_direction(self):
        if self.joystick_strength <= 0:
            return None

        if abs(self.joystick_x) >= abs(self.joystick_y):
            return "right" if self.joystick_x > 0 else "left"

        return "down" if self.joystick_y > 0 else "up"

    def open_menu(self):
        self.reset_joystick()
        self.game.current_stage = None

    def restart(self):
        self.__init__(self.game)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.open_menu()
                return

            if self.finished:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.restart()
                return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return

            pos = event.pos

            if self.menu_rect.collidepoint(pos):
                self.open_menu()
                return

            if self.finished:
                if self.restart_rect.collidepoint(pos):
                    self.restart()
                return

            if self.joystick_contains(pos):
                self.joystick_mouse_active = True
                self.update_joystick(pos)

        elif event.type == pygame.MOUSEMOTION:
            if self.joystick_mouse_active:
                self.update_joystick(event.pos)

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1 and self.joystick_mouse_active:
                self.reset_joystick()

        elif event.type == pygame.FINGERDOWN:
            pos = (
                int(event.x * self.game.screen.get_width()),
                int(event.y * self.game.screen.get_height())
            )

            if self.menu_rect.collidepoint(pos):
                self.open_menu()
                return

            if self.finished:
                if self.restart_rect.collidepoint(pos):
                    self.restart()
                return

            if self.joystick_finger is None and self.joystick_contains(pos):
                self.joystick_finger = event.finger_id
                self.update_joystick(pos)

        elif event.type == pygame.FINGERMOTION:
            if event.finger_id == self.joystick_finger:
                pos = (
                    int(event.x * self.game.screen.get_width()),
                    int(event.y * self.game.screen.get_height())
                )
                self.update_joystick(pos)

        elif event.type == pygame.FINGERUP:
            if event.finger_id == self.joystick_finger:
                self.reset_joystick()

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

            # Enemies become aggressive when the player is close.
            if distance < 330:
                enemy["alert"] = True

            elif distance > 470:
                enemy["alert"] = False

            if enemy["alert"] and distance > 1:
                direction_x = dx / distance
                direction_y = dy / distance

                speed = enemy["speed"] * 1.18

                enemy["x"] += direction_x * speed * dt
                enemy["y"] += direction_y * speed * dt

            else:
                # Patrol around their original position.
                angle = (
                    enemy["phase"] * 0.75
                    + enemy["angle"]
                )

                enemy["x"] += math.cos(angle) * (
                    enemy["speed"] * 0.35
                ) * dt

                enemy["y"] += math.sin(angle) * (
                    enemy["speed"] * 0.35
                ) * dt

                # Keep patrols near their home position.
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

            if distance < self.PLAYER_RADIUS + self.ENEMY_RADIUS:
                self.lives -= 1
                self.streak = 0

                self.damage_timer = 1.5
                enemy["hit_flash"] = 0.3

                # Knock the player away from the enemy.
                dx = self.player.x - enemy["x"]
                dy = self.player.y - enemy["y"]

                length = max(1, math.hypot(dx, dy))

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
        if self.finished:
            return

        self.elapsed_time += dt
        self.damage_timer = max(0, self.damage_timer - dt)
        self.feedback_timer = max(0, self.feedback_timer - dt)

        self.update_joystick_layout()

        pressed = set()
        keys = pygame.key.get_pressed()

        if keys[pygame.K_UP] or keys[pygame.K_w]:
            pressed.add("up")
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            pressed.add("down")
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            pressed.add("left")
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            pressed.add("right")

        joystick_direction = self.joystick_direction()
        if joystick_direction:
            pressed.add(joystick_direction)

        self.pressed = pressed

        # Scale movement speed by joystick displacement.
        # Keyboard movement retains the original full speed.
        original_speed = self.player.speed
        if joystick_direction and not any(
            key in pressed for key in ("up", "down", "left", "right")
            if key != joystick_direction
        ):
            self.player.speed = original_speed * self.joystick_strength

        self.player.update(
            dt,
            pressed,
            (self.WORLD_W, self.WORLD_H)
        )
        self.player.speed = original_speed

        self.update_camera()
        self.update_enemies(dt)
        self.check_enemy_collision()

        if self.finished:
            return

        for token in self.tokens:
            if not token["alive"]:
                continue

            distance = self.distance(
                self.player.x,
                self.player.y,
                token["x"],
                token["y"]
            )

            if distance < self.PLAYER_RADIUS + self.TOKEN_RADIUS:
                self.collect_token(token)
                if self.finished:
                    return

        self.update_camera()

    # ---------------------------------------------------------
    # Drawing helpers
    # ---------------------------------------------------------

    def draw_world_background(self, screen):
        screen.fill((48, 91, 67))

        tile_size = 100

        start_x = int(self.camera_x // tile_size) * tile_size
        start_y = int(self.camera_y // tile_size) * tile_size

        end_x = self.camera_x + screen.get_width() + tile_size
        end_y = self.camera_y + screen.get_height() + tile_size

        for world_y in range(start_y, int(end_y), tile_size):
            for world_x in range(start_x, int(end_x), tile_size):

                sx, sy = self.world_to_screen(world_x, world_y)

                variation = (
                    (world_x // tile_size * 13)
                    + (world_y // tile_size * 7)
                ) % 3

                colors = (
                    (54, 100, 72),
                    (50, 94, 68),
                    (57, 103, 74)
                )

                color = colors[variation]

                pygame.draw.rect(
                    screen,
                    color,
                    (sx, sy, tile_size, tile_size)
                )

                pygame.draw.rect(
                    screen,
                    (45, 84, 61),
                    (sx, sy, tile_size, tile_size),
                    1
                )

        # Decorative objects
        for decoration in self.decorations:
            x, y = decoration["x"], decoration["y"]

            if not (
                self.camera_x - 20 <= x <= end_x
                and self.camera_y - 20 <= y <= end_y
            ):
                continue

            sx, sy = self.world_to_screen(x, y)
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

    def draw_token(self, screen, token):
        x, y = self.world_to_screen(
            token["x"],
            token["y"]
        )

        if not token["alive"]:
            return

        phase = self.elapsed_time * 3 + token["phase"]

        floating_y = int(math.sin(phase) * 4)
        y += floating_y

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
            (x - radius * 2, y - radius * 2)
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

    def draw_enemy(self, screen, enemy):
        x, y = self.world_to_screen(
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

        # Alert indicator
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

    def draw_panel(self, screen, rect, color=(27, 43, 55, 225)):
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

        screen.blit(panel, rect.topleft)

    def draw_hud(self, screen):
        w, h = screen.get_size()

        # Top information panel
        top = pygame.Rect(12, 10, w - 24, 94)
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

        # Lives: positioned beside the joystick, not underneath it.
        lives_x = self.joystick_center[0] + self.joystick_radius + 35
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

            pygame.draw.circle(screen, color, (x, y), 11)
            pygame.draw.circle(screen, (255, 255, 255), (x, y), 11, 2)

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
        if self.feedback_timer > 0 and self.feedback:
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
    # Touch controls
    # ---------------------------------------------------------

    def draw_joystick(self, screen):
        cx, cy = self.joystick_center
        radius = self.joystick_radius

        base = pygame.Surface(
            (radius * 2 + 12, radius * 2 + 12),
            pygame.SRCALPHA
        )
        pygame.draw.circle(
            base, (210, 225, 235, 65),
            (radius + 6, radius + 6), radius
        )
        pygame.draw.circle(
            base, (255, 255, 255, 115),
            (radius + 6, radius + 6), radius, 3
        )
        screen.blit(base, (cx - radius - 6, cy - radius - 6))

        knob_distance = self.joystick_strength * radius
        knob_x = int(cx + self.joystick_x * knob_distance)
        knob_y = int(cy + self.joystick_y * knob_distance)
        knob_radius = max(15, radius // 3)

        pygame.draw.circle(
            screen, (38, 66, 83),
            (knob_x, knob_y), knob_radius + 3
        )
        pygame.draw.circle(
            screen, (115, 165, 190),
            (knob_x, knob_y), knob_radius
        )
        pygame.draw.circle(
            screen, (220, 240, 250),
            (knob_x, knob_y), knob_radius, 2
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

        overlay.fill((12, 20, 28, 205))
        screen.blit(overlay, (0, 0))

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

        title = "YOU WIN!" if self.won else "GAME OVER"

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

        self.draw_world_background(screen)

        # Draw collectible numbers.
        for token in self.tokens:
            self.draw_token(screen, token)

        # Draw enemies.
        for enemy in self.enemies:
            self.draw_enemy(screen, enemy)

        # Draw player in camera-relative screen coordinates.
        px, py = self.world_to_screen(
            self.player.x,
            self.player.y
        )

        # Flash when damaged.
        if self.damage_timer <= 0 or int(
            self.damage_timer * 10
        ) % 2 == 0:
            if self.player.animations:
                frame = self.player.animations[self.player.direction][
                    self.player.frame_index
                ]
                rect = frame.get_rect(center=(px, py))
                screen.blit(frame, rect)
            else:
                pygame.draw.circle(
                    screen,
                    (90, 130, 190),
                    (px, py),
                    self.PLAYER_RADIUS
                )
                pygame.draw.circle(
                    screen,
                    (255, 255, 255),
                    (px - 8, py - 5),
                    4
                )
                pygame.draw.circle(
                    screen,
                    (255, 255, 255),
                    (px + 8, py - 5),
                    4
                )

        # HUD and controls
        self.draw_hud(screen)
        if not self.finished:
            self.draw_joystick(screen)

        if self.finished:
            self.draw_result(screen)