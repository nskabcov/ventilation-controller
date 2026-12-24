from machine import Pin
from time import ticks_ms, ticks_diff, sleep_ms

DEBOUNCE_MS = 35

buttons = [
    ("MINUS", Pin(5, Pin.IN, Pin.PULL_UP)),
    ("OK", Pin(6, Pin.IN, Pin.PULL_UP)),
    ("PLUS", Pin(7, Pin.IN, Pin.PULL_UP)),
]

stable = [pin.value() for _, pin in buttons]
previous = stable.copy()
changed_at = [ticks_ms()] * len(buttons)

print("Button debounce test")

while True:
    now = ticks_ms()

    for i, (name, pin) in enumerate(buttons):
        value = pin.value()

        if value != previous[i]:
            previous[i] = value
            changed_at[i] = now

        if value != stable[i]:
            if ticks_diff(now, changed_at[i]) >= DEBOUNCE_MS:
                stable[i] = value

                if value == 0:
                    print(name, "PRESS")
                else:
                    print(name, "RELEASE")

    sleep_ms(5)
