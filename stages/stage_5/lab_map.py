# -*- coding: utf-8 -*-
"""Stage 5 - Precomputed collision data and cached foreground."""

from pathlib import Path
import pygame


class LabMap:

    WHITE = (255, 255, 255)
    RED = (255, 0, 0)
    MAGENTA = (255, 0, 255)

    WHITE_THRESHOLD = (8, 8, 8, 255)
    RED_THRESHOLD = (70, 70, 70, 255)
    MAGENTA_THRESHOLD = (70, 70, 70, 255)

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
                "Visual and collision maps must have "
                "identical dimensions."
            )

        target_size = (
            self.world_width,
            self.world_height
        )

        # -------------------------------------------------
        # 2. Scale images
        # -------------------------------------------------

        self.image = pygame.transform.smoothscale(
            visual,
            target_size
        )

        collision = pygame.transform.scale(
            collision,
            target_size
        )

        # -------------------------------------------------
        # 3. Create masks ONCE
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

        # White + Red = Walkable
        walkable_mask = white_mask.copy()
        walkable_mask.draw(red_mask, (0, 0))

        # Red + Magenta = Foreground
        foreground_mask = red_mask.copy()
        foreground_mask.draw(magenta_mask, (0, 0))

        # -------------------------------------------------
        # 4. Convert collision mask to bytearray
        # -------------------------------------------------

        # Each pixel:
        # 1 = Walkable
        # 0 = Blocked

        walkable_surface = pygame.Surface(
            target_size,
            depth=24
        )

        walkable_mask.to_surface(
            surface=walkable_surface,
            setcolor=(1, 0, 0),
            unsetcolor=(0, 0, 0)
        )

        raw_data = pygame.image.tostring(
            walkable_surface,
            "RGB"
        )

        row_bytes = self.world_width * 3

        self.walkable_data = []

        for y in range(self.world_height):

            start = y * row_bytes
            end = start + row_bytes

            # Extract the first RGB channel.
            row = bytearray(
                raw_data[start:end:3]
            )

            self.walkable_data.append(row)

        # -------------------------------------------------
        # 5. Extract foreground components ONCE
        # -------------------------------------------------

        self.foreground_pieces = []

        components = foreground_mask.connected_components()

        for component in components:

            rects = component.get_bounding_rects()

            if not rects:
                continue

            rect = rects[0]

            if rect.width == 0 or rect.height == 0:
                continue

            local_mask = pygame.mask.Mask(rect.size)

            local_mask.draw(
                component,
                (-rect.x, -rect.y)
            )

            alpha_mask = local_mask.to_surface(
                setcolor=(255, 255, 255, 255),
                unsetcolor=(0, 0, 0, 0)
            )

            piece = (
                self.image
                .subsurface(rect)
                .copy()
                .convert_alpha()
            )

            piece.blit(
                alpha_mask,
                (0, 0),
                special_flags=pygame.BLEND_RGBA_MULT
            )

            self.foreground_pieces.append(
                (rect.copy(), piece)
            )

        # -------------------------------------------------
        # 6. Cleanup temporary data
        # -------------------------------------------------

        del visual
        del collision

        del white_mask
        del red_mask
        del magenta_mask

        del walkable_mask
        del foreground_mask
        del components

        del walkable_surface
        del raw_data

        print(
            "[LabMap] Collision data cached:",
            self.world_width,
            "x",
            self.world_height
        )

        print(
            "[LabMap] Foreground pieces:",
            len(self.foreground_pieces)
        )

        print(
            "[LabMap] Walkable pixels:",
            sum(row.count(1) for row in self.walkable_data)
        )

    # -------------------------------------------------
    # Collision - memory lookup only
    # -------------------------------------------------

    def is_walkable(self, x, y):

        px = int(x)
        py = int(y)

        if not (
            0 <= px < self.world_width
            and 0 <= py < self.world_height
        ):
            return False

        return self.walkable_data[py][px] == 1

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

        for x, y in points:

            if not self.is_walkable(x, y):
                return False

        return True

    # -------------------------------------------------
    # Background rendering
    # -------------------------------------------------

    def draw(self, surface, camera):

        camera_x = round(camera.x)
        camera_y = round(camera.y)

        surface.blit(
            self.image,
            (-camera_x, -camera_y)
        )

    # -------------------------------------------------
    # Cached foreground rendering
    # -------------------------------------------------

    def draw_foreground(self, surface, camera):

        if not self.foreground_pieces:
            return

        camera_x = round(camera.x)
        camera_y = round(camera.y)

        screen_rect = pygame.Rect(
            camera_x,
            camera_y,
            surface.get_width(),
            surface.get_height()
        )

        for world_rect, piece in self.foreground_pieces:

            if not world_rect.colliderect(screen_rect):
                continue

            surface.blit(
                piece,
                (
                    world_rect.x - camera_x,
                    world_rect.y - camera_y
                )
            )
