from machine import Pin, SPI
from time import sleep_ms

import st7789py

from display import Display
from buttons import Buttons
from menu import Menu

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
buttons = Buttons()
menu = Menu()

percent = 30

while True:
    for name, event in buttons.poll():
        action = menu.handle(name, event)

        if action:
            percent = max(30, min(100, percent + action * 10))
            menu.dirty = True

    menu.tick()
    if menu.dirty:
        menu.render(display, 19.5, percent, 2000)

    display.flush_one()
    sleep_ms(5)
