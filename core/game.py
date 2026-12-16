import importlib.util
import sys
import traceback
from pathlib import Path

import pygame

from core.player import Player


PROJECT_ROOT = Path(__file__).resolve().parent.parent
STAGES_DIR = PROJECT_ROOT / "stages"


class Game:
    """هسته‌ی بازی: مدیریت منو، کشف مرحله‌ها و اجرای امن آن‌ها."""

    def __init__(self):
        pygame.init()
        self.width, self.height = 900, 600
        self.screen = pygame.display.set_mode(
            (self.width, self.height), pygame.RESIZABLE
        )
        pygame.display.set_caption("Math Adventure")
        self.clock = pygame.time.Clock()
        self.running = True

        self.font = self._font(27)
        self.small_font = self._font(17)
        self.title_font = self._font(42)

        self.bg = (235, 239, 245)
        self.panel = (255, 255, 255)
        self.ink = (42, 54, 73)
        self.muted = (111, 123, 142)
        self.button = (190, 205, 225)
        self.button_hover = (140, 170, 210)
        self.danger = (170, 65, 65)

        self.player = None
        try:
            self.player = Player()
        except Exception:
            # مشکل sprite نباید مانع بالا آمدن منو و سیستم مرحله‌ها شود.
            traceback.print_exc()

        self.stages = []
        self.stage_errors = []
        self.current_stage = None
        self.current_stage_info = None
        self.last_error = ""
        self.discover_stages()

        self.menu_scroll = 0
        self.stage_cards = []

    @staticmethod
    def _font(size):
        # فونت پیش‌فرض Pygame روی همه‌ی سیستم‌ها موجود است.
        return pygame.font.Font(None, size)

    def discover_stages(self):
        """هر پوشه‌ی معتبر در stages یک مرحله است؛ خطای یک پوشه مستقل است."""
        self.stages.clear()
        self.stage_errors.clear()

        STAGES_DIR.mkdir(parents=True, exist_ok=True)

        for folder in sorted(STAGES_DIR.iterdir(), key=lambda p: p.name.lower()):
            if not folder.is_dir() or folder.name.startswith((".", "_")):
                continue

            stage_file = folder / "stage.py"
            if not stage_file.is_file():
                self.stage_errors.append(
                    f"{folder.name}: فایل stage.py وجود ندارد"
                )
                continue

            module_name = f"_game_stage_{folder.name}"
            try:
                spec = importlib.util.spec_from_file_location(
                    module_name, stage_file
                )
                if spec is None or spec.loader is None:
                    raise ImportError("ساخت ماژول ممکن نشد")

                module = importlib.util.module_from_spec(spec)
                # بعضی ماژول‌ها هنگام import به حضورشان در sys.modules نیاز دارند.
                sys.modules[module_name] = module
                try:
                    spec.loader.exec_module(module)
                except Exception:
                    sys.modules.pop(module_name, None)
                    raise

                stage_class = getattr(module, "Stage", None)
                if stage_class is None or not isinstance(stage_class, type):
                    raise TypeError("کلاس Stage تعریف نشده است")

                stage_id = getattr(stage_class, "STAGE_ID", None)
                title = getattr(stage_class, "STAGE_NAME", None)
                description = getattr(stage_class, "STAGE_DESCRIPTION", "")

                if not isinstance(stage_id, str) or not stage_id.strip():
                    raise ValueError("STAGE_ID باید یک متن غیرخالی باشد")
                if not isinstance(title, str) or not title.strip():
                    raise ValueError("STAGE_NAME باید یک متن غیرخالی باشد")

                for method_name in ("__init__", "handle_event", "update", "draw"):
                    method = getattr(stage_class, method_name, None)
                    if not callable(method):
                        raise TypeError(f"متد {method_name} وجود ندارد")

                self.stages.append({
                    "id": stage_id,
                    "name": title,
                    "description": str(description),
                    "folder": folder,
                    "module_name": module_name,
                    "class": stage_class,
                })

            except Exception as exc:
                self.stage_errors.append(f"{folder.name}: {type(exc).__name__}: {exc}")
                print(f"[Stage skipped] {folder.name}: {exc}")
                traceback.print_exc()

        # شناسه‌ی تکراری باعث رفتار مبهم در منو می‌شود؛ فقط اولین مورد می‌ماند.
        unique = []
        seen_ids = set()
        for info in self.stages:
            if info["id"] in seen_ids:
                self.stage_errors.append(
                    f'{info["folder"].name}: شناسه‌ی تکراری {info["id"]}'
                )
                continue
            seen_ids.add(info["id"])
            unique.append(info)
        self.stages = unique

    def open_stage(self, info):
        """مرحله فقط هنگام انتخاب ساخته می‌شود؛ شکست آن به منو برمی‌گرداند."""
        try:
            instance = info["class"](self)
            for method_name in ("handle_event", "update", "draw"):
                if not callable(getattr(instance, method_name, None)):
                    raise TypeError(f"متد نمونه‌ی {method_name} قابل استفاده نیست")

            self.current_stage = instance
            self.current_stage_info = info
            self.last_error = ""
            return True
        except Exception as exc:
            self.current_stage = None
            self.current_stage_info = None
            self.last_error = f'مرحله‌ی «{info["name"]}» بارگذاری نشد: {exc}'
            traceback.print_exc()
            return False

    def close_stage(self, error=None):
        self.current_stage = None
        self.current_stage_info = None
        if error:
            self.last_error = f"مرحله به دلیل خطا بسته شد: {error}"
            traceback.print_exc()

    def _draw_text(self, text, font, color, center):
        image = font.render(str(text), True, color)
        rect = image.get_rect(center=center)
        self.screen.blit(image, rect)
        return rect

    def draw_menu(self):
        self.screen.fill(self.bg)
        w, h = self.screen.get_size()

        self._draw_text("ماجراجویی ریاضی", self.title_font, self.ink, (w // 2, 65))
        self._draw_text(
            "یک مرحله را برای ورود انتخاب کن",
            self.small_font, self.muted, (w // 2, 105)
        )

        panel_rect = pygame.Rect(35, 135, w - 70, h - 175)
        pygame.draw.rect(self.screen, self.panel, panel_rect, border_radius=18)

        self.stage_cards = []
        card_h = 76
        gap = 12
        inner_x = panel_rect.x + 20
        inner_w = panel_rect.w - 40
        y = panel_rect.y + 18 - self.menu_scroll

        clip = self.screen.get_clip()
        self.screen.set_clip(panel_rect.inflate(-8, -8))

        if not self.stages:
            self._draw_text(
                "هنوز هیچ مرحله‌ی معتبری پیدا نشد.",
                self.font, self.muted, (w // 2, panel_rect.centery)
            )

        for index, info in enumerate(self.stages, start=1):
            rect = pygame.Rect(inner_x, y, inner_w, card_h)
            self.stage_cards.append((rect, info))
            if rect.bottom >= panel_rect.top and rect.top <= panel_rect.bottom:
                pygame.draw.rect(
                    self.screen, (232, 238, 247), rect, border_radius=12
                )
                pygame.draw.rect(
                    self.screen, self.button, rect, 2, border_radius=12
                )
                self._draw_text(
                    f'{index}. {info["name"]}',
                    self.font, self.ink, (rect.centerx, rect.centery - 10)
                )
                if info["description"]:
                    self._draw_text(
                        info["description"][:85],
                        self.small_font, self.muted,
                        (rect.centerx, rect.centery + 17)
                    )
            y += card_h + gap

        self.screen.set_clip(clip)

        if self.last_error:
            error_text = self.last_error
            self._draw_text(
                error_text[:100], self.small_font, self.danger,
                (w // 2, h - 18)
            )

    def handle_menu_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                for rect, info in self.stage_cards:
                    if rect.collidepoint(event.pos):
                        self.open_stage(info)
                        break
            elif event.button == 4:
                self.menu_scroll = max(0, self.menu_scroll - 45)
            elif event.button == 5:
                self.menu_scroll += 45

        elif event.type == pygame.FINGERDOWN:
            pos = (
                int(event.x * self.screen.get_width()),
                int(event.y * self.screen.get_height())
            )
            for rect, info in self.stage_cards:
                if rect.collidepoint(pos):
                    self.open_stage(info)
                    break

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_DOWN:
                self.menu_scroll += 45
            elif event.key == pygame.K_UP:
                self.menu_scroll = max(0, self.menu_scroll - 45)
            elif event.key == pygame.K_r:
                self.discover_stages()
                self.menu_scroll = 0

    def run(self):
        while self.running:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    continue

                if event.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode(
                        event.size, pygame.RESIZABLE
                    )
                    continue

                if self.current_stage is None:
                    self.handle_menu_event(event)
                else:
                    try:
                        self.current_stage.handle_event(event)
                    except Exception as exc:
                        self.close_stage(exc)

            if self.current_stage is None:
                self.draw_menu()
            else:
                try:
                    self.current_stage.update(dt)
                    self.current_stage.draw(self.screen)
                except Exception as exc:
                    self.close_stage(exc)
                    self.draw_menu()

            pygame.display.flip()

        pygame.quit()
