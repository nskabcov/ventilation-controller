import framebuf

from font import GLYPHS, WIDTH, HEIGHT
from icons import draw_icon

SCREEN_WIDTH = 240
SCREEN_HEIGHT = 280
ROW_HEIGHT = 40
ROW_COUNT = 7


def rgb565(r, g, b):
    color = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((color & 0xFF) << 8) | (color >> 8)


BACKGROUND = rgb565(12, 16, 20)
FOREGROUND = rgb565(235, 239, 242)
SELECTED = rgb565(26, 43, 36)
ACCENT = rgb565(140, 214, 174)
ORANGE = rgb565(240, 190, 118)
MUTED = rgb565(135, 150, 160)
ERROR = rgb565(255, 85, 85)
BORDER = rgb565(55, 66, 73)
TEMP_COLD = rgb565(100, 175, 255)
TEMP_HOT = rgb565(245, 210, 90)


def draw_text(buffer, text, x, y, color, scale=2):
    for char in text:
        bitmap = GLYPHS.get(ord(char), GLYPHS[63])

        for row, bits in enumerate(bitmap):
            for col in range(WIDTH):
                if bits & (0x80 >> col):
                    buffer.fill_rect(
                        x + col * scale,
                        y + row * scale,
                        scale, scale, color,
                    )

        x += WIDTH * scale


class Display:

    def __init__(self, screen):
        self.screen = screen
        self.pixels = bytearray(SCREEN_WIDTH * ROW_HEIGHT * 2)
        self.buffer = framebuf.FrameBuffer(
            self.pixels, SCREEN_WIDTH,
            ROW_HEIGHT, framebuf.RGB565,
        )

        self.rows = [None] * ROW_COUNT
        self.drawn = [None] * ROW_COUNT
        self.clear()

    def clear(self):
        for index in range(ROW_COUNT):
            self.set_row(index, "")

    def set_row(self, index, text="", icon=None,
                color=FOREGROUND, icon_color=None,
                selected=False, center=False,
                scale=None, divider=False):

        self.rows[index] = (
            "text", str(text), icon, color,
            icon_color, selected, center, scale, divider,
        )

    def set_pair(self, index, label, value,
                 label_color=MUTED, value_color=FOREGROUND,
                 large=True, divider=False):

        self.rows[index] = (
            "pair", str(label), str(value),
            label_color, value_color, large, divider,
        )

    def set_dual(self, index, left_label, left_value,
                 right_label, right_value,
                 left_color=FOREGROUND, right_color=FOREGROUND,
                 large=True):

        self.rows[index] = (
            "dual", str(left_label), str(left_value),
            str(right_label), str(right_value),
            left_color, right_color, large,
        )

    def set_bar(self, index, percent, color=ACCENT):
        self.rows[index] = (
            "bar", max(0, min(100, percent)), color,
        )

    def render_text(self, item, margin):
        _, text, icon, color, icon_color, selected, center, scale, divider = item

        self.buffer.fill(SELECTED if selected else BACKGROUND)

        x = margin

        if icon:
            draw_icon(self.buffer, icon, 8, 8,
                      color if icon_color is None else icon_color)
            x = 40

        available = SCREEN_WIDTH - x - margin

        if scale is None:
            scale = 2 if len(text) * WIDTH * 2 <= available else 1

        text = text[:available // (WIDTH * scale)]

        if center and icon is None:
            x = (SCREEN_WIDTH - len(text) * WIDTH * scale) // 2

        y = (ROW_HEIGHT - HEIGHT * scale) // 2

        draw_text(self.buffer, text, x, y, color, scale)

        if divider:
            self.buffer.hline(
                margin, ROW_HEIGHT - 2,
                SCREEN_WIDTH - margin * 2, BORDER,
            )

    def render_pair(self, item, margin):
        _, label, value, label_color, value_color, large, divider = item

        scale = 2 if large else 1
        right = SCREEN_WIDTH - margin
        x = right - len(value) * WIDTH * scale

        if x < margin + len(label) * WIDTH + 8:
            scale = 1
            x = right - len(value) * WIDTH

        label = label[:max(0, (x - margin - 8) // WIDTH)]

        draw_text(self.buffer, label, margin, 12, label_color, 1)
        draw_text(
            self.buffer, value, x,
            (ROW_HEIGHT - HEIGHT * scale) // 2,
            value_color, scale,
        )

        if divider:
            self.buffer.hline(
                margin, ROW_HEIGHT - 2,
                SCREEN_WIDTH - margin * 2, BORDER,
            )

    def render_dual(self, item):
        _, ll, lv, rl, rv, lc, rc, large = item

        cells = (
            (8, 116, ll, lv, lc),
            (124, 232, rl, rv, rc),
        )

        scale = 2 if large else 1

        for left, right, label, value, color in cells:
            needed = len(label) * WIDTH + 4 + len(value) * WIDTH * scale

            if needed > right - left:
                scale = 1

        for left, right, label, value, color in cells:
            x = right - len(value) * WIDTH * scale

            draw_text(self.buffer, label, left, 12, MUTED, 1)

            draw_text(
                self.buffer, value, x,
                (ROW_HEIGHT - HEIGHT * scale) // 2,
                color, scale,
            )

        self.buffer.vline(119, 8, 24, BORDER)

    def render_bar(self, item):
        _, percent, color = item

        segments = 10
        width = 17
        gap = 4
        x = 17

        for i in range(segments):
            active = percent >= (i + 1) * 10

            self.buffer.fill_rect(
                x + i * (width + gap), 12,
                width, 16, color if active else BORDER,
            )

    def flush_one(self):
        for index in range(ROW_COUNT):
            item = self.rows[index]

            if item == self.drawn[index]:
                continue

            self.buffer.fill(BACKGROUND)
            margin = 20 if index in (0, 6) else 12

            if item[0] == "text":
                self.render_text(item, margin)

            elif item[0] == "pair":
                self.render_pair(item, margin)

            elif item[0] == "dual":
                self.render_dual(item)

            elif item[0] == "bar":
                self.render_bar(item)

            self.screen.blit_buffer(
                self.pixels, 0, index * ROW_HEIGHT,
                SCREEN_WIDTH, ROW_HEIGHT,
            )

            self.drawn[index] = item
            return True

        return False
