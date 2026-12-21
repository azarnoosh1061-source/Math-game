# -*- coding: utf-8 -*-

import math
import random
from collections import OrderedDict

import pygame

from player.char import Player
from player.controller import PlayerController
from camera.camera import Camera


class Chunk:

    SIZE = 512
    TILE_SIZE = 100

    COLORS = (
        (54, 100, 72),
        (50, 94, 68),
        (57, 103, 74)
    )

    def __init__(self, chunk_x, chunk_y):
        self.chunk_x = chunk_x
        self.chunk_y = chunk_y
        self.x = chunk_x * self.SIZE
        self.y = chunk_y * self.SIZE

        seed = (
            chunk_x * 73856093
            ^ chunk_y * 19349663
            ^ 4182
        )

        rng = random.Random(seed)
        self.decorations = []

        for _ in range(35):
            self.decorations.append({
                "x": rng.randint(10, self.SIZE - 10),
                "y": rng.randint(10, self.SIZE - 10),
                "kind": rng.choice(("grass", "stone", "flower")),
                "size": rng.randint(3, 8)
            })

        # Render the static chunk once and reuse it.
        self.surface = pygame.Surface(
            (self.SIZE, self.SIZE)
        ).convert()
        self.render()

    def render(self):
        surface = self.surface
        surface.fill((48, 91, 67))

        start_x = (self.x // self.TILE_SIZE) * self.TILE_SIZE
        start_y = (self.y // self.TILE_SIZE) * self.TILE_SIZE
        end_x = self.x + self.SIZE
        end_y = self.y + self.SIZE

        for wy in range(start_y, end_y, self.TILE_SIZE):
            for wx in range(start_x, end_x, self.TILE_SIZE):
                variation = (
                    (wx // self.TILE_SIZE * 13)
                    + (wy // self.TILE_SIZE * 7)
                ) % 3

                rect = pygame.Rect(
                    wx - self.x,
                    wy - self.y,
                    min(self.TILE_SIZE, end_x - wx),
                    min(self.TILE_SIZE, end_y - wy)
                )

                pygame.draw.rect(
                    surface,
                    self.COLORS[variation],
                    rect
                )
                pygame.draw.rect(
                    surface,
                    (45, 84, 61),
                    rect,
                    1
                )

        for decoration in self.decorations:
            dx = decoration["x"]
            dy = decoration["y"]
            size = decoration["size"]

            if decoration["kind"] == "grass":
                pygame.draw.line(
                    surface,
                    (106, 143, 89),
                    (dx, dy),
                    (dx + size, dy - size),
                    2
                )
            elif decoration["kind"] == "stone":
                pygame.draw.circle(
                    surface,
                    (112, 124, 112),
                    (dx, dy),
                    size
                )
            else:
                pygame.draw.circle(
                    surface,
                    (205, 190, 130),
                    (dx, dy),
                    max(2, size // 2)
                )

    def draw(self, screen, camera):
        screen.blit(
            self.surface,
            (
                round(self.x - camera.x),
                round(self.y - camera.y)
            )
        )


class ChunkManager:

    LOAD_RADIUS = 2
    CACHE_LIMIT = 36

    def __init__(self):
        self.chunks = {}
        self.cache = OrderedDict()
        self.center_chunk = None

    def update(self, player_x, player_y):
        cx = math.floor(player_x / Chunk.SIZE)
        cy = math.floor(player_y / Chunk.SIZE)

        if self.center_chunk == (cx, cy):
            return

        self.center_chunk = (cx, cy)
        required = set()

        for y in range(
            cy - self.LOAD_RADIUS,
            cy + self.LOAD_RADIUS + 1
        ):
            for x in range(
                cx - self.LOAD_RADIUS,
                cx + self.LOAD_RADIUS + 1
            ):
                key = (x, y)
                required.add(key)

                if key in self.chunks:
                    continue

                if key in self.cache:
                    chunk = self.cache.pop(key)
                    self.cache[key] = chunk
                else:
                    chunk = Chunk(x, y)
                    self.cache[key] = chunk

                self.chunks[key] = chunk

        for key in list(self.chunks):
            if key not in required:
                del self.chunks[key]

        while len(self.cache) > self.CACHE_LIMIT:
            self.cache.popitem(last=False)

    def draw(self, screen, camera):
        screen.fill((48, 91, 67))

        screen_w, screen_h = screen.get_size()
        left = camera.x
        top = camera.y
        right = left + screen_w
        bottom = top + screen_h

        for chunk in self.chunks.values():
            if chunk.x + Chunk.SIZE <= left:
                continue
            if chunk.y + Chunk.SIZE <= top:
                continue
            if chunk.x >= right:
                continue
            if chunk.y >= bottom:
                continue

            chunk.draw(screen, camera)


class AbsoluteValueHuntStage:

    STAGE_NAME = "Absolute Value Hunt"
    STAGE_DESCRIPTION = "Explore the map, find numbers and avoid enemies"

    REQUIRED_STREAK = 5
    PLAYER_SPAWN = (260, 300)

    TOKEN_COUNT = 13
    ENEMY_COUNT = 5

    PLAYER_RADIUS = 23
    TOKEN_RADIUS = 25
    ENEMY_RADIUS = 24

    def __init__(self, game):
        self.game = game
        self.screen = game.screen

        self.player = Player(self.PLAYER_SPAWN[0], self.PLAYER_SPAWN[1])
        self.controller = PlayerController(self.screen)

        self.camera = Camera(0, 0, infinite=True)
        self.chunk_manager = ChunkManager()

        self.menu_rect = pygame.Rect(0, 0, 1, 1)
        self.restart_rect = pygame.Rect(0, 0, 1, 1)

        self.score = 0
        self.streak = 0
        self.round_number = 1

        self.finished = False
        self.won = False

        self.feedback_timer = 0
        self.feedback = ""
        self.feedback_color = game.INK
        self.elapsed_time = 0

        self.tokens = []
        self.enemies = []

        radius = self.TOKEN_RADIUS
        self.token_glow = pygame.Surface(
            (radius * 4, radius * 4),
            pygame.SRCALPHA
        )
        pygame.draw.circle(
            self.token_glow,
            (255, 220, 100, 35),
            (radius * 2, radius * 2),
            radius * 2
        )

        self.target_number = 0
        self.correct_answer = 0

        self.chunk_manager.update(self.player.x, self.player.y)
        self.generate_enemies()
        self.new_round()

        self.camera.snap_to(self.player, self.screen)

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
            x = self.player.x + random.randint(-1100, 1100)
            y = self.player.y + random.randint(-1100, 1100)

            if self.distance(x, y, self.player.x, self.player.y) < minimum_distance:
                continue

            return x, y

        return self.player.x + 1200, self.player.y + 1200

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

    def new_round(self):
        self.round_number = self.streak + 1

        self.target_number = random.choice([
            n for n in range(-9, 10) if n != 0
        ])
        self.correct_answer = abs(self.target_number)

        candidates = {self.correct_answer, -self.correct_answer}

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

        self.show_feedback("Find the correct number!", self.game.GOOD, 2.0)

    def collect_token(self, token):
        if not token["alive"] or self.finished:
            return

        token["alive"] = False

        if token["value"] == self.correct_answer:
            self.score += 100
            self.streak += 1

            self.show_feedback("CORRECT! +100", self.game.GOOD, 1.4)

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
                1.8
            )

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
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.restart()
                return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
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

        if not self.finished:
            self.controller.handle_event(event)

    def update_enemies(self, dt):
        for enemy in self.enemies:
            enemy["phase"] += dt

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

                enemy["x"] += direction_x * speed * dt
                enemy["y"] += direction_y * speed * dt
            else:
                angle = enemy["phase"] * 0.75 + enemy["angle"]

                enemy["x"] += math.cos(angle) * enemy["speed"] * 0.35 * dt
                enemy["y"] += math.sin(angle) * enemy["speed"] * 0.35 * dt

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

    def update_player(self, dt, direction):
        dx, dy = direction
        moving = abs(dx) > 0.001 or abs(dy) > 0.001

        if moving:
            strength = min(1.0, math.hypot(dx, dy))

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
        else:
            self.player.frame_index = 0
            self.player.animation_timer = 0.0

    def update(self, dt):
        self.screen = self.game.screen

        if self.finished:
            return

        self.elapsed_time += dt
        self.feedback_timer = max(0, self.feedback_timer - dt)

        self.controller.update_screen(self.screen)
        direction = self.controller.get_direction()

        self.update_player(dt, direction)

        self.chunk_manager.update(self.player.x, self.player.y)
        self.update_enemies(dt)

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

        self.camera.update(self.player, self.screen, dt)

    def draw_world_background(self, screen):
        self.chunk_manager.draw(screen, self.camera)

    def draw_token(self, screen, token):
        if not token["alive"]:
            return

        x, y = self.camera.world_to_screen(token["x"], token["y"])

        phase = self.elapsed_time * 3 + token["phase"]
        y += int(math.sin(phase) * 4)

        radius = self.TOKEN_RADIUS

        pygame.draw.ellipse(
            screen,
            (32, 54, 39),
            (x - 19, y + 19, 38, 10)
        )

        screen.blit(
            self.token_glow,
            (x - radius * 2, y - radius * 2)
        )

        pygame.draw.circle(screen, (244, 202, 92), (x, y), radius)
        pygame.draw.circle(screen, (255, 238, 170), (x, y), radius, 3)
        pygame.draw.circle(screen, (183, 133, 52), (x, y), radius - 5, 2)

        self.game.draw_text(
            screen,
            str(token["value"]),
            self.game.small_font,
            (55, 53, 42),
            (x, y)
        )

    def draw_enemy(self, screen, enemy):
        x, y = self.camera.world_to_screen(enemy["x"], enemy["y"])
        radius = self.ENEMY_RADIUS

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

        pygame.draw.circle(screen, body_color, (x, y), radius)
        pygame.draw.circle(screen, (91, 43, 58), (x, y), radius, 3)

        pygame.draw.circle(screen, (255, 255, 255), (x - 8, y - 5), 6)
        pygame.draw.circle(screen, (255, 255, 255), (x + 8, y - 5), 6)
        pygame.draw.circle(screen, (35, 35, 45), (x - 7, y - 5), 3)
        pygame.draw.circle(screen, (35, 35, 45), (x + 9, y - 5), 3)

        if enemy["alert"]:
            pygame.draw.circle(screen, (255, 80, 80), (x, y - 36), 5)

    def draw_panel(self, screen, rect, color=(27, 43, 55, 225)):
        panel = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(panel, color, panel.get_rect(), border_radius=14)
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
            (top.x + 145, top.y + 21)
        )

        self.game.draw_text(
            screen,
            f"| {self.target_number} | = ?",
            self.game.title_font,
            (255, 224, 120),
            (top.x + 145, top.y + 62)
        )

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

        self.menu_rect = pygame.Rect(w - 106, h - 66, 94, 50)

        self.game.rounded_button(
            screen,
            self.menu_rect,
            "MENU",
            self.game.small_font,
            pygame.mouse.get_pos(),
            active=False
        )

        if self.feedback_timer > 0 and self.feedback:
            box = pygame.Rect(w // 2 - 180, 118, 360, 42)
            self.draw_panel(screen, box)

            self.game.draw_text(
                screen,
                self.feedback,
                self.game.small_font,
                self.feedback_color,
                box.center
            )

    def draw_result(self, screen):
        w, h = screen.get_size()

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((12, 20, 28, 205))
        screen.blit(overlay, (0, 0))

        panel = pygame.Rect(
            w // 2 - min(220, w // 2 - 15),
            h // 2 - 140,
            min(440, w - 30),
            280
        )

        pygame.draw.rect(screen, (36, 54, 68), panel, border_radius=22)
        pygame.draw.rect(
            screen,
            (230, 230, 230),
            panel,
            2,
            border_radius=22
        )

        self.game.draw_text(
            screen,
            "YOU WIN!",
            self.game.title_font,
            (120, 230, 160),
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

    def draw(self, screen):
        self.screen = screen

        self.draw_world_background(screen)

        for token in self.tokens:
            self.draw_token(screen, token)

        for enemy in self.enemies:
            self.draw_enemy(screen, enemy)

        px, py = self.camera.world_to_screen(
            self.player.x,
            self.player.y
        )
        self.player.draw(screen, (px, py))

        self.draw_hud(screen)

        if not self.finished:
            self.controller.draw(screen)

        if self.finished:
            self.draw_result(screen)
