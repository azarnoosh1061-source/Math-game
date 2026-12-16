# -*- coding: utf-8 -*-
"""Stage 3: Unlock the door by solving addition and subtraction clues."""

import random
import pygame


class LockedDoorStage:
    STAGE_NAME = "رمز دروازه"
    STAGE_DESCRIPTION = "با حل جمع و تفریق، رمز در را پیدا کن"

    def __init__(self, game):
        self.game = game
        w, h = game.screen.get_size()
        self.player = game.Player(w * 0.28, h * 0.55)
        self.touch_directions = set()
        self.buttons = game.control_buttons(game.screen)
        self.door_open = False
        self.keypad_open = False
        self.finished = False
        self.feedback = ""
        self.feedback_color = game.INK
        self.entered = ""
        self.questions = [self.make_question() for _ in range(4)]
        self.password = "".join(str(answer) for _, answer in self.questions)
        self.key_rects = []
        self.interact_rect = pygame.Rect(0, 0, 1, 1)
        self.panel_rect = pygame.Rect(0, 0, 1, 1)

    @staticmethod
    def make_question():
        operation = random.choice(("+", "-"))
        if operation == "+":
            a = random.randint(0, 9)
            b = random.randint(0, 9 - a)
            return (f"{a} + {b} = ?", a + b)
        a = random.randint(1, 9)
        b = random.randint(0, a)
        return (f"{a} - {b} = ?", a - b)

    def near_door(self):
        w, h = self.game.screen.get_size()
        door_center = (w - 92, h // 2)
        return abs(self.player.x - door_center[0]) < 115 and abs(
            self.player.y - door_center[1]) < 125

    def add_digit(self, digit):
        if self.finished or not self.keypad_open:
            return
        if len(self.entered) < 4:
            self.entered += str(digit)
            self.feedback = ""

    def submit(self):
        if not self.keypad_open or self.finished:
            return
        if len(self.entered) != 4:
            self.feedback = "Enter all 4 digits"
            self.feedback_color = self.game.BAD
            return
        if self.entered == self.password:
            self.door_open = True
            self.keypad_open = False
            self.finished = True
            self.feedback = "ACCESS GRANTED!"
            self.feedback_color = self.game.GOOD
        else:
            self.entered = ""
            self.feedback = "Wrong code - try again"
            self.feedback_color = self.game.BAD

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.current_stage = None
                return
            if self.keypad_open:
                if event.key == pygame.K_BACKSPACE:
                    self.entered = self.entered[:-1]
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.submit()
                elif event.unicode.isdigit():
                    self.add_digit(event.unicode)
            elif event.key in (pygame.K_e, pygame.K_RETURN) and self.near_door():
                self.keypad_open = True
                self.entered = ""
                self.feedback = ""

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.keypad_open:
                self.handle_keypad_click(pos)
            elif self.near_door() and self.interact_rect.collidepoint(pos):
                self.keypad_open = True
                self.entered = ""
                self.feedback = ""
            else:
                direction = self.direction_at(pos)
                if direction:
                    self.touch_directions.add(direction)

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.touch_directions.clear()

        elif event.type == pygame.FINGERDOWN:
            pos = (int(event.x * self.game.screen.get_width()),
                   int(event.y * self.game.screen.get_height()))
            if self.keypad_open:
                self.handle_keypad_click(pos)
            elif self.near_door() and self.interact_rect.collidepoint(pos):
                self.keypad_open = True
                self.entered = ""
                self.feedback = ""
            else:
                direction = self.direction_at(pos)
                if direction:
                    self.touch_directions.add(direction)

        elif event.type == pygame.FINGERUP:
            self.touch_directions.clear()

    def direction_at(self, pos):
        for name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                return name
        return None

    def handle_keypad_click(self, pos):
        for rect, value in self.key_rects:
            if rect.collidepoint(pos):
                if value == "OK":
                    self.submit()
                elif value == "DEL":
                    self.entered = self.entered[:-1]
                else:
                    self.add_digit(value)
                return

    def update(self, dt):
        w, h = self.game.screen.get_size()
        self.buttons = self.game.control_buttons(self.game.screen)

        if self.keypad_open or self.finished:
            self.touch_directions.clear()
            return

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

        self.player.update(dt, pressed, (w - 90, h - 80))
        self.player.x = max(55, min(w - 155, self.player.x))
        self.player.y = max(145, min(h - 85, self.player.y))
        self.pressed = pressed

    def draw_room(self, screen):
        w, h = screen.get_size()
        screen.fill((214, 221, 213))
        pygame.draw.rect(screen, (185, 196, 184), (0, 0, w, 105))
        pygame.draw.rect(screen, (89, 105, 91), (0, 100, w, 12))
        pygame.draw.rect(screen, (89, 105, 91), (0, h - 18, w, 18))
        for x in range(20, w, 90):
            pygame.draw.line(screen, (198, 207, 196), (x, 118), (x, h - 20), 2)
        for y in range(145, h, 75):
            pygame.draw.line(screen, (198, 207, 196), (0, y), (w, y), 2)

        door = pygame.Rect(w - 145, h // 2 - 100, 92, 200)
        pygame.draw.rect(screen, (93, 65, 48), door, border_radius=8)
        inner = door.inflate(-12, -12)
        pygame.draw.rect(screen, (139, 94, 62) if not self.door_open
                         else (174, 135, 91), inner, border_radius=5)
        pygame.draw.rect(screen, (65, 47, 37), inner, 3, border_radius=5)
        if self.door_open:
            pygame.draw.polygon(screen, (235, 226, 190), [
                (door.left + 12, door.top + 8),
                (door.left + 42, door.top + 24),
                (door.left + 42, door.bottom - 24),
                (door.left + 12, door.bottom - 8)])
        pygame.draw.circle(screen, (235, 194, 85),
                           (door.right - 20, door.centery), 6)
        lock = pygame.Rect(door.left - 4, door.top + 48, 34, 42)
        pygame.draw.rect(screen, (62, 70, 82), lock, border_radius=6)
        pygame.draw.rect(screen, (190, 202, 211), lock, 2, border_radius=6)
        self.game.draw_text(screen, "LOCKED" if not self.door_open else "OPEN",
                            self.game.small_font, (255, 255, 255),
                            (door.centerx, door.top - 18))

    def draw_keypad(self, screen):
        w, h = screen.get_size()
        pw = min(420, w - 36)
        ph = min(500, h - 40)
        panel = pygame.Rect((w - pw) // 2, (h - ph) // 2, pw, ph)
        self.panel_rect = panel
        pygame.draw.rect(screen, (248, 249, 252), panel, border_radius=22)
        pygame.draw.rect(screen, (80, 98, 120), panel, 3, border_radius=22)

        self.game.draw_text(screen, "DOOR SECURITY", self.game.title_font,
                            self.game.INK, (panel.centerx, panel.y + 35))
        self.game.draw_text(screen, "Solve each sum or subtraction",
                            self.game.small_font, self.game.MUTED,
                            (panel.centerx, panel.y + 68))

        question_step = min(27, max(21, int(ph * 0.055)))
        question_start = panel.y + int(ph * 0.17)
        for i, (expression, _) in enumerate(self.questions):
            self.game.draw_text(screen, f"{i + 1}.  {expression}",
                                self.game.small_font, self.game.INK,
                                (panel.centerx, question_start + i * question_step))

        display = "  ".join(self.entered) if self.entered else "_  _  _  _"
        display_y = panel.y + int(ph * 0.43)
        display_h = max(30, min(42, int(ph * 0.085)))
        display_rect = pygame.Rect(panel.x + 28, display_y,
                                  panel.w - 56, display_h)
        pygame.draw.rect(screen, (226, 233, 241), display_rect,
                         border_radius=9)
        self.game.draw_text(screen, display, self.game.font, self.game.INK,
                            display_rect.center)

        self.key_rects = []
        gap = max(4, min(8, int(ph * 0.014)))
        key_w = min(76, (panel.w - 60 - gap * 2) // 3)
        key_h = max(25, min(38, int(ph * 0.076)))
        total_w = key_w * 3 + gap * 2
        start_x = panel.centerx - total_w // 2
        start_y = panel.y + int(ph * 0.52)
        values = ("1", "2", "3", "4", "5", "6",
                  "7", "8", "9", "DEL", "0", "OK")
        for index, value in enumerate(values):
            row, col = divmod(index, 3)
            rect = pygame.Rect(start_x + col * (key_w + gap),
                               start_y + row * (key_h + 7), key_w, key_h)
            self.key_rects.append((rect, value))
            color = (174, 203, 187) if value == "OK" else (
                (229, 218, 204) if value == "DEL" else self.game.BUTTON)
            pygame.draw.rect(screen, color, rect, border_radius=8)
            self.game.draw_text(screen, value, self.game.font,
                                self.game.INK, rect.center)

        if self.feedback:
            self.game.draw_text(screen, self.feedback, self.game.small_font,
                                self.feedback_color,
                                (panel.centerx, panel.bottom - 17))

    def draw(self, screen):
        w, h = screen.get_size()
        self.draw_room(screen)
        self.game.draw_text(screen, "THE LOCKED DOOR", self.game.title_font,
                            self.game.INK, (w // 2, 45))
        self.game.draw_text(screen, "Find the four-digit code!",
                            self.game.small_font, self.game.INK,
                            (w // 2, 79))

        if not self.door_open:
            self.player.draw(screen)

        for name, rect in self.buttons.items():
            color = (self.game.BUTTON_HOVER
                     if name in getattr(self, "pressed", set())
                     else self.game.BUTTON)
            pygame.draw.rect(screen, color, rect, border_radius=12)
            pygame.draw.rect(screen, (255, 255, 255), rect, 2,
                             border_radius=12)
            self.game.draw_arrow(screen, name, rect)

        if self.near_door() and not self.keypad_open and not self.door_open:
            self.interact_rect = pygame.Rect(w - 250, h - 78, 210, 48)
            self.game.rounded_button(
                screen, self.interact_rect, "E  -  USE KEYPAD",
                self.game.small_font, pygame.mouse.get_pos(), active=True
            )
        else:
            self.interact_rect = pygame.Rect(0, 0, 1, 1)

        if self.keypad_open:
            overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            overlay.fill((25, 34, 45, 145))
            screen.blit(overlay, (0, 0))
            self.draw_keypad(screen)

        if self.finished:
            veil = pygame.Surface((w, h), pygame.SRCALPHA)
            veil.fill((25, 34, 45, 100))
            screen.blit(veil, (0, 0))
            self.game.draw_text(screen, "DOOR UNLOCKED!",
                                self.game.title_font, self.game.GOOD,
                                (w // 2, h // 2 - 15))
            self.game.draw_text(screen, "Press ESC to return to menu",
                                self.game.small_font, (255, 255, 255),
                                (w // 2, h // 2 + 30))
        else:
            self.game.draw_text(screen, "ESC: menu",
                                self.game.small_font, self.game.MUTED,
                                (w // 2, h - 18))
