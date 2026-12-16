import pygame
import math
import sys

pygame.init()

# تنظیمات پنجره
WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode(
    (WIDTH, HEIGHT), pygame.RESIZABLE
)
pygame.display.set_caption("Math Adventure")

clock = pygame.time.Clock()

# رنگ‌ها
BG = (235, 239, 245)
BUTTON_COLOR = (190, 205, 225)
BUTTON_ACTIVE = (140, 170, 210)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------
# Sprite Sheet
# ---------------------------------------------------------------
SHEET_PATH = "assets/player.png"

COLS = 6
ROWS = 4

# ارتفاع نمایشی کاراکتر روی صفحه (عرض به‌صورت خودکار و با حفظ نسبت محاسبه می‌شود)
CHAR_HEIGHT = 110

# ردیف‌های انیمیشن
DIRECTIONS = {
    "down": 0,
    "up": 1,
    "left": 2,
    "right": 3
}

# پیکسل‌هایی که آلفای آن‌ها کمتر از این عدد باشد «نویز پس‌زمینه» حساب می‌شوند
ALPHA_THRESHOLD = 40

# تکه‌های کوچک‌تر از این مساحت (پیکسل) نویز حساب می‌شوند
MIN_PART_AREA = 16


def find_frame_rects(mask, sheet_size):
    """
    برای هر خانه‌ی جدول، دقیق‌ترین مستطیلِ دور کاراکتر را پیدا می‌کند.

    تصویر player.png به‌صورت 6x4 مساوی چیده نشده است؛ فاصله‌ی کاراکترها
    از هم یکسان نیست و موقعیت هر کاراکتر داخل خانه‌اش فرق می‌کند.
    اگر تصویر را با تقسیم مساوی ببریم، کاراکتر در هر فریم کمی به
    چپ/راست و بالا/پایین می‌پرد. برای همین مرز واقعی هر کاراکتر
    را از روی خود پیکسل‌ها پیدا می‌کنیم.
    """
    sw, sh = sheet_size
    cell_w = sw / COLS
    cell_h = sh / ROWS

    rects = [[None] * COLS for _ in range(ROWS)]

    for part in mask.get_bounding_rects():
        if part.w * part.h < MIN_PART_AREA:
            continue  # نویز

        col = min(COLS - 1, int(part.centerx // cell_w))
        row = min(ROWS - 1, int(part.centery // cell_h))

        if rects[row][col] is None:
            rects[row][col] = part
        else:
            rects[row][col] = rects[row][col].union(part)

    # اگر خانه‌ای چیزی پیدا نکرد، از برش مساوی جدول استفاده می‌کنیم
    for r in range(ROWS):
        for c in range(COLS):
            if rects[r][c] is None:
                rects[r][c] = pygame.Rect(
                    round(c * cell_w), round(r * cell_h),
                    round(cell_w), round(cell_h)
                )

    return rects


def load_animations():
    sheet = pygame.image.load(SHEET_PATH).convert_alpha()

    # ماسکِ بدنه‌ی کاراکترها (بدون نویزِ تقریباً شفاف پس‌زمینه)
    mask = pygame.mask.from_surface(sheet, ALPHA_THRESHOLD)
    clean = mask.to_surface(setsurface=sheet, unsetcolor=(0, 0, 0, 0))

    rects = find_frame_rects(mask, sheet.get_size())

    # بالاترین نقطه‌ی هر ردیف؛ مبنای هم‌ترازی عمودی
    row_top = [min(r.top for r in row) for row in rects]

    # فاصله‌ی عمودی هر فریم از بالای بوم (فقط اختلاف طبیعی داخل ردیف حفظ می‌شود)
    offsets = [
        [rects[r][c].top - row_top[r] for c in range(COLS)]
        for r in range(ROWS)
    ]

    # بوم مشترک برای همه‌ی فریم‌ها
    canvas_w = max(rect.w for row in rects for rect in row)
    canvas_h = max(
        rects[r][c].h + offsets[r][c]
        for r in range(ROWS) for c in range(COLS)
    )

    # یک ضریب مقیاس برای همه‌ی فریم‌ها (حفظ نسبت تصویر)
    scale = CHAR_HEIGHT / canvas_h
    out_w = max(1, round(canvas_w * scale))
    out_h = CHAR_HEIGHT

    animations = {}

    for name, row in DIRECTIONS.items():
        frames = []

        for col in range(COLS):
            rect = rects[row][col]

            canvas = pygame.Surface(
                (canvas_w, canvas_h), pygame.SRCALPHA
            )

            # وسط‌چین افقی (مرکز سر ثابت می‌ماند)
            x = (canvas_w - rect.w) // 2
            y = offsets[row][col]

            canvas.blit(clean, (x, y), rect)

            frames.append(
                pygame.transform.smoothscale(canvas, (out_w, out_h))
            )

        animations[name] = frames

    return animations, out_w, out_h


animations, CHAR_W, CHAR_H = load_animations()

# وضعیت کاراکتر
player_x = WIDTH / 2
player_y = HEIGHT / 2

speed = 230

direction = "down"
frame_index = 0
animation_timer = 0

ANIMATION_SPEED = 0.11
FRAME_COUNT = COLS


# ---------------------------------------------------------------
# دکمه‌های کنترلی
# ---------------------------------------------------------------
def get_buttons():
    w, h = screen.get_size()

    size = 55
    margin = 25

    center_x = margin + size * 1.5
    center_y = h - margin - size * 1.5

    return {
        "up": pygame.Rect(
            center_x - size // 2,
            center_y - size * 1.5,
            size, size
        ),
        "down": pygame.Rect(
            center_x - size // 2,
            center_y + size // 2,
            size, size
        ),
        "left": pygame.Rect(
            center_x - size * 1.5,
            center_y - size // 2,
            size, size
        ),
        "right": pygame.Rect(
            center_x + size // 2,
            center_y - size // 2,
            size, size
        )
    }


def draw_arrow(surface, name, rect, color):
    """فلش را با چندضلعی می‌کشد تا به فونت سیستم وابسته نباشد."""
    cx, cy = rect.center
    s = rect.w * 0.22

    points = {
        "up": [(cx, cy - s), (cx - s, cy + s * 0.7), (cx + s, cy + s * 0.7)],
        "down": [(cx, cy + s), (cx - s, cy - s * 0.7), (cx + s, cy - s * 0.7)],
        "left": [(cx - s, cy), (cx + s * 0.7, cy - s), (cx + s * 0.7, cy + s)],
        "right": [(cx + s, cy), (cx - s * 0.7, cy - s), (cx - s * 0.7, cy + s)],
    }

    pygame.draw.polygon(surface, color, points[name])


buttons = get_buttons()

# جهت‌های فعال با لمس یا ماوس
touch_directions = set()


def get_direction_from_pos(pos):
    for name, rect in buttons.items():
        if rect.collidepoint(pos):
            return name
    return None


# حلقه اصلی بازی
running = True

while running:

    dt = clock.tick(60) / 1000
    buttons = get_buttons()

    # دریافت رویدادها
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.VIDEORESIZE:
            screen = pygame.display.set_mode(
                event.size, pygame.RESIZABLE
            )
            buttons = get_buttons()

        # کنترل با ماوس
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                d = get_direction_from_pos(event.pos)
                if d:
                    touch_directions.add(d)

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                touch_directions.clear()

        # کنترل لمسی موبایل
        elif event.type == pygame.FINGERDOWN:
            pos = (
                int(event.x * screen.get_width()),
                int(event.y * screen.get_height())
            )

            d = get_direction_from_pos(pos)
            if d:
                touch_directions.add(d)

        elif event.type == pygame.FINGERUP:
            touch_directions.clear()

    # جهت‌های فشرده‌شده (بعد از پردازش رویدادها، تا یک فریم تأخیر نداشته باشیم)
    pressed = set(touch_directions)

    keys = pygame.key.get_pressed()

    if keys[pygame.K_UP] or keys[pygame.K_w]:
        pressed.add("up")

    if keys[pygame.K_DOWN] or keys[pygame.K_s]:
        pressed.add("down")

    if keys[pygame.K_LEFT] or keys[pygame.K_a]:
        pressed.add("left")

    if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
        pressed.add("right")

    # محاسبه حرکت
    dx = ("right" in pressed) - ("left" in pressed)
    dy = ("down" in pressed) - ("up" in pressed)

    moving = dx != 0 or dy != 0

    if moving:
        # جهت نمایش فقط از روی حرکت واقعی تعیین می‌شود
        # (اگر چپ و راست هم‌زمان فشرده شوند و خنثی شوند، جهت عوض نمی‌شود)
        if dy < 0:
            direction = "up"
        elif dy > 0:
            direction = "down"
        elif dx < 0:
            direction = "left"
        else:
            direction = "right"

        length = math.sqrt(dx * dx + dy * dy)

        dx /= length
        dy /= length

        player_x += dx * speed * dt
        player_y += dy * speed * dt

        # انیمیشن راه رفتن
        animation_timer += dt

        while animation_timer >= ANIMATION_SPEED:
            animation_timer -= ANIMATION_SPEED
            frame_index = (frame_index + 1) % FRAME_COUNT

    else:
        # حالت ایستاده
        frame_index = 0
        animation_timer = 0

    # جلوگیری از خروج کاراکتر از صفحه
    player_x = max(
        CHAR_W / 2,
        min(screen.get_width() - CHAR_W / 2, player_x)
    )

    player_y = max(
        CHAR_H / 2,
        min(screen.get_height() - CHAR_H / 2, player_y)
    )

    # رسم محیط
    screen.fill(BG)

    # رسم کاراکتر
    current_frame = animations[direction][frame_index]

    character_rect = current_frame.get_rect(
        center=(round(player_x), round(player_y))
    )

    screen.blit(current_frame, character_rect)

    # رسم دکمه‌های کنترلی
    for name, rect in buttons.items():

        color = (
            BUTTON_ACTIVE
            if name in pressed
            else BUTTON_COLOR
        )

        pygame.draw.rect(
            screen, color, rect, border_radius=12
        )

        pygame.draw.rect(
            screen, WHITE, rect, 2, border_radius=12
        )

        draw_arrow(screen, name, rect, WHITE)

    pygame.display.flip()

pygame.quit()
sys.exit()
