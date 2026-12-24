from machine import Pin, SPI
import st7789py

from display import Display, ACCENT, ORANGE

spi = SPI(
    2,
    baudrate=4_000_000,
    sck=Pin(12),
    mosi=Pin(11),
    miso=Pin(13),
)

screen = st7789py.ST7789(
    spi, 240, 280,
    reset=Pin(8, Pin.OUT),
    dc=Pin(9, Pin.OUT),
    cs=Pin(10, Pin.OUT),
    color_order=st7789py.BGR,
    custom_rotations=((0x00, 240, 280, 0, 20, False),),
)

display = Display(screen)

display.set_row(0, "PIXEL UI", color=ACCENT, center=True)
display.set_row(1, "Temperature", "temperature", icon_color=ORANGE)
display.set_row(2, "19.5°C", color=ACCENT, center=True)
display.set_row(3, "Русский", "language")
display.set_row(4, "Latviešu", "language")
display.set_row(5, "Latgalīšu", "language", selected=True)
display.set_row(6, "RPM 2000", "fan", icon_color=ACCENT)

while display.flush_one():
    pass

print("Display test completed")
