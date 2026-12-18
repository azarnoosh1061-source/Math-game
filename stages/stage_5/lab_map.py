# -*- coding: utf-8 -*-
"""Loads the visible laboratory artwork and its pixel collision mask."""

from pathlib import Path
import pygame


class LabMap:
    """
    lab_map.png: visible artwork
    collision_map.png: white = walkable, black = blocked

    Both source images must have identical dimensions and alignment.
    Collision artwork is scaled with nearest-neighbour interpolation.
    """

    def __init__(self, world_size):
        self.world_width, self.world_height = world_size
        map_dir = Path(__file__).resolve().parent / "map"

        visual_path = map_dir / "lab_map.png"
        collision_path = map_dir / "collision_map.png"

        if not visual_path.is_file():
            raise FileNotFoundError(f"Missing visual map: {visual_path}")
        if not collision_path.is_file():
            raise FileNotFoundError(f"Missing collision map: {collision_path}")

        visual = pygame.image.load(str(visual_path)).convert()
        collision = pygame.image.load(str(collision_path)).convert()

        if visual.get_size() != collision.get_size():
            raise ValueError(
                "lab_map.png and collision_map.png must have identical "
                f"dimensions; got {visual.get_size()} and {collision.get_size()}."
            )

        self.image = pygame.transform.smoothscale(
            visual, (self.world_width, self.world_height)
        )

        collision = pygame.transform.scale(
            collision, (self.world_width, self.world_height)
        )

        # Exact white pixels are walkable. Everything else is blocked.
        self.walkable_mask = pygame.mask.from_threshold(
            collision,
            (255, 255, 255, 255),
            (0, 0, 0, 0)
        )

    def is_walkable(self, x, y):
        px, py = int(x), int(y)
        if not (0 <= px < self.world_width and 0 <= py < self.world_height):
            return False
        return bool(self.walkable_mask.get_at((px, py)))

    def player_can_stand(self, center_x, center_y, half_w, half_h):
        # Nine sample points cover the centre, corners and side midpoints
        # of the player's collision footprint.
        points = (
            (center_x, center_y),
            (center_x - half_w, center_y - half_h),
            (center_x + half_w, center_y - half_h),
            (center_x - half_w, center_y + half_h),
            (center_x + half_w, center_y + half_h),
            (center_x - half_w, center_y),
            (center_x + half_w, center_y),
            (center_x, center_y - half_h),
            (center_x, center_y + half_h),
        )
        return all(self.is_walkable(x, y) for x, y in points)

    def draw(self, surface, camera):
        surface.blit(
            self.image,
            (-round(camera.x), -round(camera.y))
        )
