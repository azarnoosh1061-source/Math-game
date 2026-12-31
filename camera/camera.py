# camera/camera.py

import math


class Camera:

    def __init__(self, world_width, world_height, infinite=False):

        self.world_width = world_width
        self.world_height = world_height

        self.infinite = infinite

        self.x = 0.0
        self.y = 0.0

        self.smoothing = 8.0

    def clamp(self, value, minimum, maximum):

        return max(minimum, min(maximum, value))

    def get_target(self, player, screen):

        w, h = screen.get_size()

        target_x = player.x - w / 2
        target_y = player.y - h / 2

        if not self.infinite:

            target_x = self.clamp(
                target_x,
                0,
                max(0, self.world_width - w)
            )

            target_y = self.clamp(
                target_y,
                0,
                max(0, self.world_height - h)
            )

        return target_x, target_y

    def snap_to(self, player, screen):

        self.x, self.y = self.get_target(player, screen)

    def update(self, player, screen, dt):

        target_x, target_y = self.get_target(player, screen)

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
