
# player/controller.py

import pygame

from player.joy_stik import Joystick


class PlayerController:

    def __init__(self, screen):

        self.screen = screen
        self.joystick = Joystick(screen)

    def handle_event(self, event):

        self.joystick.handle_event(event)

    def get_direction(self):

        keys = pygame.key.get_pressed()

        dx = (
            int(keys[pygame.K_RIGHT] or keys[pygame.K_d])
            - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
        )

        dy = (
            int(keys[pygame.K_DOWN] or keys[pygame.K_s])
            - int(keys[pygame.K_UP] or keys[pygame.K_w])
        )

        joy_x, joy_y = self.joystick.get_direction()

        # Keyboard has priority while pressed.
        if dx == 0 and dy == 0:
            dx = joy_x
            dy = joy_y

        return dx, dy

    def update_screen(self, screen):

        self.joystick.screen = screen
        self.joystick.update_layout()

    def draw(self, screen):

        self.update_screen(screen)
        self.joystick.draw(screen)

    def reset(self):

        self.joystick.reset()