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


BACKGROUND = rgb565(12, 18, 30)
FOREGROUND = rgb565(235, 242, 255)
SELECTED = rgb565(30, 75, 110)
ACCENT = rgb565(70, 220, 205)
ORANGE = rgb565(255, 170, 55)
MUTED = rgb565(95, 110, 125)
ERROR = rgb565(255, 70, 70)


def draw_text(buffer, text, x, y, color, scale=2):
    for char in text:
        bitmap = GLYPHS.get(ord(char), GLYPHS[63])

        for row, bits in enumerate(bitmap):
            for col in range(WIDTH):
                if bits & (0x80 >> col):
                    buffer.fill_rect(
                        x + col * scale,
                        y + row * scale,
                        scale,
                        scale,
                        color,
                    )

        x += WIDTH * scale


class Display:

    def __init__(self, screen):
        self.screen = screen
        self.pixels = bytearray(SCREEN_WIDTH * ROW_HEIGHT * 2)
        self.buffer = framebuf.FrameBuffer(
            self.pixels,
            SCREEN_WIDTH,
            ROW_HEIGHT,
            framebuf.RGB565,
        )

        self.rows = [None] * ROW_COUNT
        self.drawn = [None] * ROW_COUNT
        self.clear()

    def clear(self):
        for index in range(ROW_COUNT):
            self.set_row(index, "")

    def set_row(self, index, text="", icon=None,
                color=FOREGROUND, icon_color=None,
                selected=False, center=False):

        self.rows[index] = (
            str(text), icon, color, icon_color,
            selected, center,
        )

    def flush_one(self):
        for index in range(ROW_COUNT):
            item = self.rows[index]

            if item == self.drawn[index]:
                continue

            text, icon, color, icon_color, selected, center = item

            bg = SELECTED if selected else BACKGROUND
            self.buffer.fill(bg)

            x = 10

            if icon:
                draw_icon(
                    self.buffer, icon, 8, 8,
                    color if icon_color is None else icon_color,
                    scale=3,
                )
                x = 40

            available = SCREEN_WIDTH - x - 8
            scale = 2 if len(text) * WIDTH * 2 <= available else 1
            text = text[:available // (WIDTH * scale)]

            if center and icon is None:
                x = (SCREEN_WIDTH - len(text) * WIDTH * scale) // 2

            y = (ROW_HEIGHT - HEIGHT * scale) // 2

            draw_text(self.buffer, text, x, y, color, scale)

            self.screen.blit_buffer(
                self.pixels, 0, index * ROW_HEIGHT,
                SCREEN_WIDTH, ROW_HEIGHT,
            )

            self.drawn[index] = item
            return True

        return False
