from machine import Pin
from time import ticks_ms, ticks_diff

from config import (
    BUTTON_MINUS_PIN,
    BUTTON_OK_PIN,
    BUTTON_PLUS_PIN,
    BUTTON_DEBOUNCE_MS,
    BUTTON_LONG_PRESS_MS,
)


class Button:

    def __init__(self, pin):
        self.pin = Pin(pin, Pin.IN, Pin.PULL_UP)
        self.stable = self.pin.value()
        self.previous = self.stable
        self.changed_at = ticks_ms()
        self.pressed_at = None
        self.long_sent = False

    def update(self, now):
        value = self.pin.value()

        if value != self.previous:
            self.previous = value
            self.changed_at = now

        if value != self.stable:
            if ticks_diff(now, self.changed_at) >= BUTTON_DEBOUNCE_MS:
                self.stable = value

                if value == 0:
                    self.pressed_at = self.changed_at
                    self.long_sent = False

                elif self.pressed_at is not None:
                    duration = ticks_diff(
                        self.changed_at, self.pressed_at
                    )
                    self.pressed_at = None

                    if not self.long_sent:
                        if duration >= BUTTON_LONG_PRESS_MS:
                            return "LONG"
                        return "SHORT"

        if self.stable == 0 and value == 0:
            if self.pressed_at is not None and not self.long_sent:
                if ticks_diff(now, self.pressed_at) >= BUTTON_LONG_PRESS_MS:
                    self.long_sent = True
                    return "LONG"

        return None


class Buttons:

    def __init__(self):
        self.buttons = (
            ("MINUS", Button(BUTTON_MINUS_PIN)),
            ("OK", Button(BUTTON_OK_PIN)),
            ("PLUS", Button(BUTTON_PLUS_PIN)),
        )

    def poll(self):
        now = ticks_ms()
        events = []

        for name, button in self.buttons:
            event = button.update(now)

            if event is not None:
                events.append((name, event))

        return events
