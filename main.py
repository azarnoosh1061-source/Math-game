# -*- coding: utf-8 -*-
"""Math Adventure - Modular Game Engine."""

import traceback


import pygame

from stage_manager import StageManager
from player.char import Player


TITLE = "Math Adventure"
START_SIZE = (900, 600)
FPS = 60

BG = (235, 239, 245)
PANEL = (255, 255, 255)
INK = (42, 54, 73)
MUTED = (111, 123, 142)
BUTTON = (190, 205, 225)
BUTTON_HOVER = (140, 170, 210)
GOOD = (48, 145, 100)
BAD = (185, 70, 70)


# ---------------------------------------------------------
# Persian text support
# ---------------------------------------------------------

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def shape_text(value):
        return get_display(
            arabic_reshaper.reshape(str(value))
        )

    PERSIAN_TEXT_AVAILABLE = True

except Exception:

    def shape_text(value):
        return str(value)

    PERSIAN_TEXT_AVAILABLE = False


# ---------------------------------------------------------
# Shared UI
# ---------------------------------------------------------

def draw_text(surface, text, font, color, center):

    image = font.render(
        shape_text(text),
        True,
        color
    )

    rect = image.get_rect(center=center)
    surface.blit(image, rect)

    return rect


def rounded_button(
    surface,
    rect,
    label,
    font,
    mouse_pos,
    active=False
):

    hovered = rect.collidepoint(mouse_pos)

    color = (
        BUTTON_HOVER
        if hovered or active
        else BUTTON
    )

    pygame.draw.rect(
        surface,
        color,
        rect,
        border_radius=13
    )

    pygame.draw.rect(
        surface,
        (255, 255, 255),
        rect,
        2,
        border_radius=13
    )

    draw_text(
        surface,
        label,
        font,
        INK,
        rect.center
    )


def draw_arrow(
    surface,
    name,
    rect,
    color=(255, 255, 255)
):

    cx, cy = rect.center
    s = rect.w * 0.22

    points = {
        "up": [
            (cx, cy - s),
            (cx - s, cy + s * 0.7),
            (cx + s, cy + s * 0.7)
        ],

        "down": [
            (cx, cy + s),
            (cx - s, cy - s * 0.7),
            (cx + s, cy - s * 0.7)
        ],

        "left": [
            (cx - s, cy),
            (cx + s * 0.7, cy - s),
            (cx + s * 0.7, cy + s)
        ],

        "right": [
            (cx + s, cy),
            (cx - s * 0.7, cy - s),
            (cx - s * 0.7, cy + s)
        ]
    }

    pygame.draw.polygon(
        surface,
        color,
        points[name]
    )


def control_buttons(screen):

    w, h = screen.get_size()

    size = max(
        44,
        min(58, int(min(w, h) * 0.10))
    )

    margin = 20

    center_x = margin + size * 1.5
    center_y = h - margin - size * 1.5

    return {
        "up": pygame.Rect(
            center_x - size // 2,
            center_y - size * 1.5,
            size,
            size
        ),

        "down": pygame.Rect(
            center_x - size // 2,
            center_y + size // 2,
            size,
            size
        ),

        "left": pygame.Rect(
            center_x - size * 1.5,
            center_y - size // 2,
            size,
            size
        ),

        "right": pygame.Rect(
            center_x + size // 2,
            center_y - size // 2,
            size,
            size
        )
    }


# ---------------------------------------------------------
# Main Game
# ---------------------------------------------------------

class Game:

    def __init__(self):

        pygame.init()

        self.screen = pygame.display.set_mode(
            START_SIZE,
            pygame.RESIZABLE
        )

        pygame.display.set_caption(TITLE)

        self.clock = pygame.time.Clock()
        self.running = True

        # Fonts
        self.font = pygame.font.Font(None, 30)
        self.small_font = pygame.font.Font(None, 21)
        self.title_font = pygame.font.Font(None, 47)

        # Shared player class.
        # Kept for compatibility with older stages.
        self.Player = Player

        # Shared UI
        self.control_buttons = control_buttons
        self.draw_text = draw_text
        self.rounded_button = rounded_button
        self.draw_arrow = draw_arrow

        self.BG = BG
        self.PANEL = PANEL
        self.INK = INK
        self.MUTED = MUTED

        self.BUTTON = BUTTON
        self.BUTTON_HOVER = BUTTON_HOVER

        self.GOOD = GOOD
        self.BAD = BAD

        # Stage management
        self.stage_manager = StageManager(self)

        self.stage_cards = []

        self.last_error = ""
        self.menu_scroll = 0

        self.discover_stages()

    # -----------------------------------------------------
    # Stage manager interface
    # -----------------------------------------------------

    @property
    def stages(self):
        return self.stage_manager.stages

    @property
    def current_stage(self):
        return self.stage_manager.current_stage

    @current_stage.setter
    def current_stage(self, value):
        self.stage_manager.current_stage = value

    def discover_stages(self):

        self.stage_manager.discover_stages()

        if self.stage_manager.last_error:
            self.last_error = (
                self.stage_manager.last_error
            )

    def open_stage(self, stage_class):

        self.stage_manager.open_stage(stage_class)

        self.last_error = (
            self.stage_manager.last_error
        )

    # -----------------------------------------------------
    # Main menu
    # -----------------------------------------------------

    def draw_menu(self):

        self.screen.fill(BG)

        w, h = self.screen.get_size()

        draw_text(
            self.screen,
            "MATH ADVENTURE",
            self.title_font,
            INK,
            (w // 2, 68)
        )

        draw_text(
            self.screen,
            "Choose a stage",
            self.small_font,
            MUTED,
            (w // 2, 108)
        )

        panel = pygame.Rect(
            30,
            140,
            w - 60,
            h - 185
        )

        pygame.draw.rect(
            self.screen,
            PANEL,
            panel,
            border_radius=18
        )

        self.stage_cards = []

        card_h = 82
        gap = 13

        y = panel.y + 18 - self.menu_scroll

        inner_x = panel.x + 18
        inner_w = panel.w - 36

        old_clip = self.screen.get_clip()

        self.screen.set_clip(
            panel.inflate(-8, -8)
        )

        for index, stage_class in enumerate(
            self.stages,
            1
        ):

            rect = pygame.Rect(
                inner_x,
                y,
                inner_w,
                card_h
            )

            self.stage_cards.append(
                (rect, stage_class)
            )

            if (
                rect.bottom >= panel.top
                and rect.top <= panel.bottom
            ):

                pygame.draw.rect(
                    self.screen,
                    (232, 238, 247),
                    rect,
                    border_radius=13
                )

                pygame.draw.rect(
                    self.screen,
                    BUTTON,
                    rect,
                    2,
                    border_radius=13
                )

                draw_text(
                    self.screen,
                    f"{index}. {stage_class.STAGE_NAME}",
                    self.font,
                    INK,
                    (
                        rect.centerx,
                        rect.centery - 11
                    )
                )

                draw_text(
                    self.screen,
                    stage_class.STAGE_DESCRIPTION,
                    self.small_font,
                    MUTED,
                    (
                        rect.centerx,
                        rect.centery + 17
                    )
                )

            y += card_h + gap

        self.screen.set_clip(old_clip)

        if self.last_error:

            draw_text(
                self.screen,
                self.last_error[:90],
                self.small_font,
                BAD,
                (w // 2, h - 17)
            )

    # -----------------------------------------------------
    # Menu events
    # -----------------------------------------------------

    def handle_menu_event(self, event):

        if event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1:

                for rect, stage_class in self.stage_cards:

                    if rect.collidepoint(event.pos):

                        self.open_stage(stage_class)
                        break

            elif event.button == 4:

                self.menu_scroll = max(
                    0,
                    self.menu_scroll - 45
                )

            elif event.button == 5:

                self.menu_scroll += 45

        elif event.type == pygame.FINGERDOWN:

            pos = (
                int(event.x * self.screen.get_width()),
                int(event.y * self.screen.get_height())
            )

            for rect, stage_class in self.stage_cards:

                if rect.collidepoint(pos):

                    self.open_stage(stage_class)
                    break

        elif event.type == pygame.KEYDOWN:

            if event.key == pygame.K_DOWN:

                self.menu_scroll += 45

            elif event.key == pygame.K_UP:

                self.menu_scroll = max(
                    0,
                    self.menu_scroll - 45
                )

            elif event.key == pygame.K_r:

                self.discover_stages()
                self.menu_scroll = 0

    # -----------------------------------------------------
    # Main loop
    # -----------------------------------------------------

    def run(self):

        while self.running:

            dt = min(
                self.clock.tick(FPS) / 1000.0,
                0.05
            )

            for event in pygame.event.get():

                if event.type == pygame.QUIT:

                    self.running = False
                    continue

                if event.type == pygame.VIDEORESIZE:

                    self.screen = pygame.display.set_mode(
                        event.size,
                        pygame.RESIZABLE
                    )

                    continue

                if self.current_stage is None:

                    self.handle_menu_event(event)

                else:

                    try:

                        self.current_stage.handle_event(
                            event
                        )

                    except Exception as exc:

                        self.current_stage = None

                        self.last_error = (
                            f"Stage closed after an error: {exc}"
                        )

                        traceback.print_exc()

            if self.current_stage is None:

                self.draw_menu()

            else:

                try:

                    self.current_stage.update(dt)

                    self.current_stage.draw(
                        self.screen
                    )

                except Exception as exc:

                    self.current_stage = None

                    self.last_error = (
                        f"Stage closed after an error: {exc}"
                    )

                    traceback.print_exc()

                    self.draw_menu()

            pygame.display.flip()

        pygame.quit()


# ---------------------------------------------------------
# Entry point
# ---------------------------------------------------------








def main():

    game = Game()
    game.run()


if __name__ == "__main__":

    main()
