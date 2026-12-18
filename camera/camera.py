# camera/camera.py

import math


class Camera:

    def __init__(self, world_width, world_height):

        self.world_width = world_width
        self.world_height = world_height

        self.x = 0.0
        self.y = 0.0

        self.smoothing = 8.0

    def clamp(self, value, minimum, maximum):

        return max(minimum, min(maximum, value))

    def snap_to(self, player, screen):

        w, h = screen.get_size()

        self.x = self.clamp(
            player.x - w / 2,
            0,
            max(0, self.world_width - w)
        )

        self.y = self.clamp(
            player.y - h / 2,
            0,
            max(0, self.world_height - h)
        )

    def update(self, player, screen, dt):

        w, h = screen.get_size()

        target_x = self.clamp(
            player.x - w / 2,
            0,
            max(0, self.world_width - w)
        )

        target_y = self.clamp(
            player.y - h / 2,
            0,
            max(0, self.world_height - h)
        )

        factor = 1.0 - math.exp(
            -self.smoothing * min(dt, 0.1)
        )

        self.x += (target_x - self.x) * factor
        self.y += (target_y - self.y) * factor

    def world_to_screen(self, x, y):

        return (
            round(x - self.x),
            round(y - self.y)
        )

    def screen_to_world(self, x, y):

        return (
            x + self.x,
            y + self.y
        )
