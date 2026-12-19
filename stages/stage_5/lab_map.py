# -*- coding: utf-8 -*-
"""Optimized pixel collision and foreground system."""

from pathlib import Path
import pygame


class LabMap:

    # -------------------------------------------------
    # Configuration
    # -------------------------------------------------

    CHUNK_SIZE = 256

    # Walkable colors
    WHITE = (255, 255, 255)

    # Foreground + Walkable
    RED = (255, 0, 0)

    # Foreground + Unwalkable
    MAGENTA = (255, 0, 255)

    # Color tolerances.
    WHITE_THRESHOLD = (8, 8, 8, 255)
    RED_THRESHOLD = (70, 70, 70, 255)
    MAGENTA_THRESHOLD = (70, 70, 70, 255)

    # -------------------------------------------------
    # Initialization
    # -------------------------------------------------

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
        # 1. Load images
        # -------------------------------------------------

        visual = pygame.image.load(
            str(visual_path)
        ).convert()

        collision = pygame.image.load(
            str(collision_path)
        ).convert()

        if visual.get_size() != collision.get_size():
            raise ValueError(
                "lab_map.png and collision_map.png "
                "must have identical dimensions."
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
        # 3. Detect color masks
        # -------------------------------------------------

        white_mask = pygame.mask.from_threshold(
            collision,
            (*self.WHITE, 255),
            self.WHITE_THRESHOLD
        )

        red_mask = pygame.mask.from_threshold(
            collision,
            (*self.RED, 255),
            self.RED_THRESHOLD
        )

        magenta_mask = pygame.mask.from_threshold(
            collision,
            (*self.MAGENTA, 255),
            self.MAGENTA_THRESHOLD
        )

        # -------------------------------------------------
        # 4. Build walkable mask
        # -------------------------------------------------

        self.walkable_mask = white_mask.copy()
        self.walkable_mask.draw(red_mask, (0, 0))

        # -------------------------------------------------
        # 5. Build cropped foreground chunks
        # -------------------------------------------------

        # Each entry stores:
        # (cropped_surface, offset_inside_original_chunk)
        #
        # This avoids blitting transparent pixels in every frame.

        self.foreground_chunks = {}

        chunk_size = self.CHUNK_SIZE

        for top in range(0, self.world_height, chunk_size):

            for left in range(0, self.world_width, chunk_size):

                width = min(
                    chunk_size,
                    self.world_width - left
                )

                height = min(
                    chunk_size,
                    self.world_height - top
                )

                rect = pygame.Rect(left, top, width, height)
                collision_chunk = collision.subsurface(rect)

                red_chunk = pygame.mask.from_threshold(
                    collision_chunk,
                    (*self.RED, 255),
                    self.RED_THRESHOLD
                )

                magenta_chunk = pygame.mask.from_threshold(
                    collision_chunk,
                    (*self.MAGENTA, 255),
                    self.MAGENTA_THRESHOLD
                )

                red_chunk.draw(magenta_chunk, (0, 0))

                if red_chunk.count() == 0:
                    continue

                alpha_mask = red_chunk.to_surface(
                    setcolor=(255, 255, 255, 255),
                    unsetcolor=(0, 0, 0, 0)
                )

                foreground = (
                    self.image
                    .subsurface(rect)
                    .copy()
                    .convert_alpha()
                )

                foreground.blit(
                    alpha_mask,
                    (0, 0),
                    special_flags=pygame.BLEND_RGBA_MULT
                )

                # Crop transparent margins. Only the actual foreground
                # area will be sent to the renderer.
                bounds = foreground.get_bounding_rect(min_alpha=1)

                if bounds.width == 0 or bounds.height == 0:
                    continue

                cropped_foreground = foreground.subsurface(
                    bounds
                ).copy()

                self.foreground_chunks[(left, top)] = (
                    cropped_foreground,
                    (bounds.x, bounds.y)
                )

        # -------------------------------------------------
        # 6. Cleanup
        # -------------------------------------------------

        del visual
        del collision
        del white_mask
        del red_mask
        del magenta_mask

        print(
            "[LabMap] Foreground chunks:",
            len(self.foreground_chunks)
        )

        print(
            "[LabMap] Walkable pixels:",
            self.walkable_mask.count()
        )

    # -------------------------------------------------
    # Collision
    # -------------------------------------------------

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

    # -------------------------------------------------
    # Background rendering
    # -------------------------------------------------

    def draw(self, surface, camera):

        surface.blit(
            self.image,
            (
                -round(camera.x),
                -round(camera.y)
            )
        )

    # -------------------------------------------------
    # Foreground rendering
    # -------------------------------------------------

    def draw_foreground(self, surface, camera):

        if not self.foreground_chunks:
            return

        chunk_size = self.CHUNK_SIZE

        camera_x = round(camera.x)
        camera_y = round(camera.y)

        screen_width = surface.get_width()
        screen_height = surface.get_height()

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

        start_x = (world_left // chunk_size) * chunk_size
        start_y = (world_top // chunk_size) * chunk_size

        for top in range(start_y, world_bottom, chunk_size):

            for left in range(start_x, world_right, chunk_size):

                chunk_data = self.foreground_chunks.get((left, top))

                if chunk_data is None:
                    continue

                foreground, offset = chunk_data

                draw_x = left + offset[0] - camera_x
                draw_y = top + offset[1] - camera_y

                # Skip chunks whose cropped foreground is outside
                # the screen before issuing the blit.
                if (
                    draw_x >= screen_width
                    or draw_y >= screen_height
                    or draw_x + foreground.get_width() <= 0
                    or draw_y + foreground.get_height() <= 0
                ):
                    continue

                surface.blit(
                    foreground,
                    (draw_x, draw_y)
                )
