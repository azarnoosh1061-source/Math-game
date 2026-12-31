# player/joy_stik.py

import math
import pygame


class Joystick:

    def __init__(self, screen):

        self.screen = screen

        self.radius = 55
        self.center = (85, 0)

        self.x = 0.0
        self.y = 0.0
        self.strength = 0.0

        self.active_finger = None
        self.mouse_active = False

        self.update_layout()

    def update_layout(self):

        w, h = self.screen.get_size()

        self.radius = max(
            70,
            min(108, int(min(w, h) * 0.168))
        )

        margin = max(
            25,
            int(min(w, h) * 0.045)
        )

        self.center = (
            margin + self.radius,
            h - margin - self.radius
        )

    def contains(self, pos):

        return math.hypot(
            pos[0] - self.center[0],
            pos[1] - self.center[1]
        ) <= self.radius * 1.65

    def move(self, pos):

        cx, cy = self.center

        dx = pos[0] - cx
        dy = pos[1] - cy

        distance = math.hypot(dx, dy)

        if distance == 0:

            self.x = 0
            self.y = 0
            self.strength = 0

            return

        self.x = dx / distance
        self.y = dy / distance

        normalized = min(
            distance / self.radius,
            1.0
        )

        deadzone = 0.13

        self.strength = (
            0.0
            if normalized < deadzone
            else (normalized - deadzone) / (1 - deadzone)
        )

    def reset(self):

        self.active_finger = None
        self.mouse_active = False

        self.x = 0
        self.y = 0
        self.strength = 0

    def handle_event(self, event):

        if event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1 and self.contains(event.pos):

                self.mouse_active = True
                self.move(event.pos)

        elif event.type == pygame.MOUSEMOTION:

            if self.mouse_active:
                self.move(event.pos)

        elif event.type == pygame.MOUSEBUTTONUP:

            if event.button == 1 and self.mouse_active:
                self.reset()

        elif event.type == pygame.FINGERDOWN:

            pos = (
                int(event.x * self.screen.get_width()),
                int(event.y * self.screen.get_height())
            )

            if (
                self.active_finger is None
                and self.contains(pos)
            ):

                self.active_finger = event.finger_id
                self.move(pos)

        elif event.type == pygame.FINGERMOTION:

            if event.finger_id == self.active_finger:

                pos = (
                    int(event.x * self.screen.get_width()),
                    int(event.y * self.screen.get_height())
                )

                self.move(pos)

        elif event.type == pygame.FINGERUP:

            if event.finger_id == self.active_finger:
                self.reset()

    def get_direction(self):

        if self.strength <= 0:
            return 0.0, 0.0

        return (
            self.x * self.strength,
            self.y * self.strength
        )

    def draw(self, surface):

        cx, cy = self.center
        radius = self.radius

        base = pygame.Surface(
            (radius * 2 + 12, radius * 2 + 12),
            pygame.SRCALPHA
        )

        pygame.draw.circle(
            base,
            (210, 225, 235, 65),
            (radius + 6, radius + 6),
            radius
        )

        pygame.draw.circle(
            base,
            (255, 255, 255, 115),
            (radius + 6, radius + 6),
            radius,
            3
        )

        surface.blit(
            base,
            (cx - radius - 6, cy - radius - 6)
        )

        knob_distance = self.strength * radius

        knob_x = int(cx + self.x * knob_distance)
        knob_y = int(cy + self.y * knob_distance)

        knob_radius = max(15, radius // 3)

        pygame.draw.circle(
            surface,
            (38, 66, 83),
            (knob_x, knob_y),
            knob_radius + 3
        )

        pygame.draw.circle(
            surface,
            (115, 165, 190),
            (knob_x, knob_y),
            knob_radius
        )

        pygame.draw.circle(
            surface,
            (220, 240, 250),
            (knob_x, knob_y),
            knob_radius,
            2
        )
