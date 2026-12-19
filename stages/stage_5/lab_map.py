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
    # Each RGB channel is checked independently.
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

        # White = Walkable
        white_mask = pygame.mask.from_threshold(
            collision,
            (*self.WHITE, 255),
            self.WHITE_THRESHOLD
        )

        # Red = Walkable + Foreground
        red_mask = pygame.mask.from_threshold(
            collision,
            (*self.RED, 255),
            self.RED_THRESHOLD
        )

        # Magenta = Unwalkable + Foreground
        magenta_mask = pygame.mask.from_threshold(
            collision,
            (*self.MAGENTA, 255),
            self.MAGENTA_THRESHOLD
        )

        # -------------------------------------------------
        # 4. Build walkable mask
        # -------------------------------------------------

        # Only white and red are walkable.
        self.walkable_mask = white_mask.copy()

        self.walkable_mask.draw(
            red_mask,
            (0, 0)
        )

        # Magenta is intentionally NOT added here.

        # -------------------------------------------------
        # 5. Build combined foreground mask
        # -------------------------------------------------

        # Both red and magenta must be rendered
        # above the player.

        foreground_mask = red_mask.copy()

        foreground_mask.draw(
            magenta_mask,
            (0, 0)
        )

        # -------------------------------------------------
        # 6. Extract foreground chunks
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

                

                # Fast local extraction using the source masks.
                red_chunk = pygame.mask.from_threshold(
                    collision.subsurface(rect),
                    (*self.RED, 255),
                    self.RED_THRESHOLD
                )

                magenta_chunk = pygame.mask.from_threshold(
                    collision.subsurface(rect),
                    (*self.MAGENTA, 255),
                    self.MAGENTA_THRESHOLD
                )

                red_chunk.draw(
                    magenta_chunk,
                    (0, 0)
                )

                if red_chunk.count() == 0:
                    continue

                # Convert mask to alpha surface.
                alpha_mask = red_chunk.to_surface(
                    setcolor=(255, 255, 255, 255),
                    unsetcolor=(0, 0, 0, 0)
                )

                # Extract original artwork.
                foreground = (
                    self.image
                    .subsurface(rect)
                    .copy()
                    .convert_alpha()
                )

                # Keep only foreground pixels.
                foreground.blit(
                    alpha_mask,
                    (0, 0),
                    special_flags=pygame.BLEND_RGBA_MULT
                )

                self.foreground_chunks[(left, top)] = foreground

        # -------------------------------------------------
        # 7. Cleanup
        # -------------------------------------------------

        del visual
        del collision

        del white_mask
        del red_mask
        del magenta_mask
        del foreground_mask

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

                surface.blit(
                    foreground,
                    (
                        left - camera_x,
                        top - camera_y
                    )
                )
