# -*- coding: utf-8 -*-
"""Optimized laboratory map with pixel collision and foreground layers."""

from pathlib import Path
import pygame


class LabMap:

    # Size of each pre-rendered foreground chunk.
    CHUNK_SIZE = 256

    # Collision map colors
    WHITE = (255, 255, 255, 255)
    RED = (255, 0, 0, 255)

    def __init__(self, world_size):

        self.world_width, self.world_height = world_size

        map_dir = Path(__file__).resolve().parent / "map"

        visual_path = map_dir / "lab_map.png"
        collision_path = map_dir / "collision_map.png"

        if not visual_path.is_file():
            raise FileNotFoundError(
                f"Missing visual map: {visual_path}"
            )

        if not collision_path.is_file():
            raise FileNotFoundError(
                f"Missing collision map: {collision_path}"
            )

        # -------------------------------------------------
        # 1. Load source images
        # -------------------------------------------------

        visual = pygame.image.load(
            str(visual_path)
        ).convert()

        collision = pygame.image.load(
            str(collision_path)
        ).convert()

        if visual.get_size() != collision.get_size():

            raise ValueError(
                "lab_map.png and collision_map.png must "
                "have identical dimensions."
            )

        # -------------------------------------------------
        # 2. Resize images
        # -------------------------------------------------

        self.image = pygame.transform.smoothscale(
            visual,
            (self.world_width, self.world_height)
        )

        collision = pygame.transform.scale(
            collision,
            (self.world_width, self.world_height)
        )

        # -------------------------------------------------
        # 3. Build collision masks
        # -------------------------------------------------

        # White = walkable
        white_mask = pygame.mask.from_threshold(
            collision,
            self.WHITE,
            (8, 8, 8, 8)
        )

        # Red = walkable + foreground
        RED_THRESHOLD = (50, 100, 100, 255)
        red_mask = pygame.mask.from_threshold(
            collision,
            self.RED,
            RED_THRESHOLD
        )

        # Combine white and red into one walkable mask.
        # Mask.draw performs a native mask operation.
        self.walkable_mask = white_mask

        self.walkable_mask.draw(
            red_mask,
            (0, 0)
        )

        # -------------------------------------------------
        # 4. Extract foreground chunks
        # -------------------------------------------------

        self.foreground_chunks = {}

        chunk_size = self.CHUNK_SIZE

        for top in range(
            0,
            self.world_height,
            chunk_size
        ):

            for left in range(
                0,
                self.world_width,
                chunk_size
            ):

                width = min(
                    chunk_size,
                    self.world_width - left
                )

                height = min(
                    chunk_size,
                    self.world_height - top
                )

                rect = pygame.Rect(
                    left,
                    top,
                    width,
                    height
                )

                # Analyze only this small collision region.
                collision_chunk = collision.subsurface(rect)

                chunk_mask = pygame.mask.from_threshold(
                    collision_chunk,
                    self.RED,
                    RED_THRESHOLD
                )

                # No red pixels: no need to store this chunk.
                if chunk_mask.count() == 0:
                    continue

                # Convert red mask to an alpha mask.
                alpha_mask = chunk_mask.to_surface(
                    setcolor=(255, 255, 255, 255),
                    unsetcolor=(0, 0, 0, 0)
                )

                # Crop the corresponding visual map region.
                foreground = (
                    self.image
                    .subsurface(rect)
                    .copy()
                    .convert_alpha()
                )

                # Keep original artwork only where collision
                # pixels are red. Everything else becomes transparent.
                foreground.blit(
                    alpha_mask,
                    (0, 0),
                    special_flags=pygame.BLEND_RGBA_MULT
                )

                # Store only chunks containing red pixels.
                self.foreground_chunks[(left, top)] = foreground

        # Temporary surfaces are no longer needed.
        del visual
        del collision
        del white_mask
        del red_mask

        print(
            "[LabMap] Foreground chunks:",
            len(self.foreground_chunks)
        )

    # -----------------------------------------------------
    # Collision
    # -----------------------------------------------------

    def is_walkable(self, x, y):

        px = int(x)
        py = int(y)

        if not (
            0 <= px < self.world_width
            and 0 <= py < self.world_height
        ):
            return False

        return bool(
            self.walkable_mask.get_at((px, py))
        )

    def player_can_stand(
        self,
        center_x,
        center_y,
        half_w,
        half_h
    ):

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

        return all(
            self.is_walkable(x, y)
            for x, y in points
        )

    # -----------------------------------------------------
    # Background rendering
    # -----------------------------------------------------

    def draw(self, surface, camera):

        surface.blit(
            self.image,
            (
                -round(camera.x),
                -round(camera.y)
            )
        )

    # -----------------------------------------------------
    # Foreground rendering
    # -----------------------------------------------------

    def draw_foreground(self, surface, camera):

        if not self.foreground_chunks:
            return

        chunk_size = self.CHUNK_SIZE

        camera_x = round(camera.x)
        camera_y = round(camera.y)

        screen_width = surface.get_width()
        screen_height = surface.get_height()

        # Visible world rectangle.
        world_left = max(0, camera_x)
        world_top = max(0, camera_y)

        world_right = min(
            self.world_width,
            camera_x + screen_width
        )

        world_bottom = min(
            self.world_height,
            camera_y + screen_height
        )

        if (
            world_left >= world_right
            or world_top >= world_bottom
        ):
            return

        # Find only the chunks intersecting the camera.
        start_x = (
            world_left // chunk_size
        ) * chunk_size

        start_y = (
            world_top // chunk_size
        ) * chunk_size

        for top in range(
            start_y,
            world_bottom,
            chunk_size
        ):

            for left in range(
                start_x,
                world_right,
                chunk_size
            ):

                foreground = self.foreground_chunks.get(
                    (left, top)
                )

                if foreground is None:
                    continue

                screen_x = left - camera_x
                screen_y = top - camera_y

                surface.blit(
                    foreground,
                    (screen_x, screen_y)
                )
