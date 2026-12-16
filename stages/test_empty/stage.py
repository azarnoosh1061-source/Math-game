"""یک مرحله‌ی خالی برای آزمایش کشف و بارگذاری مرحله‌ها."""
import pygame


class Stage:
    STAGE_ID = "test_empty"
    STAGE_NAME = "مرحله‌ی آزمایشی"
    STAGE_DESCRIPTION = "مرحله‌ای خالی برای بررسی سیستم بارگذاری"

    def __init__(self, game):
        self.game = game
        self.background = (235, 239, 245)
        self.font = pygame.font.Font(None, 30)

    def handle_event(self, event):
        # بازگشت به منو با Escape یا دکمه‌ی راست ماوس
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.game.close_stage()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self.game.close_stage()

    def update(self, dt):
        pass

    def draw(self, screen):
        screen.fill(self.background)
        text = self.font.render(
            "مرحله‌ی آزمایشی خالی است - برای بازگشت Escape را بزنید",
            True, (55, 67, 86)
        )
        screen.blit(text, text.get_rect(center=screen.get_rect().center))
