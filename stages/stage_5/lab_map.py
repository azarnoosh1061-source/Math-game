# -*- coding: utf-8 -*-
"""Stage 5 - Cached foreground components and pixel collision."""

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

        # 1. Load images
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

        # 2. Scale images
        target_size = (
            self.world_width,
            self.world_height
        )

        self.image = pygame.transform.smoothscale(
            visual,
            target_size
        )

        collision = pygame.transform.scale(
            collision,
            target_size
        )

        # 3. Process collision colors ONCE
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

        # Walkable areas: white + red
        self.walkable_mask = white_mask.copy()
        self.walkable_mask.draw(red_mask, (0, 0))

        # Foreground areas: red + magenta
        foreground_mask = red_mask.copy()
        foreground_mask.draw(magenta_mask, (0, 0))

        # 4. Extract connected foreground components ONCE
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

        # 5. Cleanup temporary processing data
        del visual
        del collision
        del white_mask
        del red_mask
        del magenta_mask
        del foreground_mask
        del components

        print(
            "[LabMap] Cached foreground pieces:",
            len(self.foreground_pieces)
        )

        print(
            "[LabMap] Walkable pixels:",
            self.walkable_mask.count()
        )

        print(
            "[LabMap] Foreground cached successfully."
        )

    # Collision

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

    # Background rendering

    def draw(self, surface, camera):

        camera_x = round(camera.x)
        camera_y = round(camera.y)

        surface.blit(
            self.image,
            (-camera_x, -camera_y)
        )

    # Cached foreground rendering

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
