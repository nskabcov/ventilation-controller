from time import ticks_ms, ticks_diff
from i18n import LANGUAGES, tr, get_language, set_language
from settings import load_language, save_language
from display import (ACCENT, ORANGE, MUTED, ERROR, FOREGROUND,
                     TEMP_COLD, TEMP_HOT)


def temperature_color(value):
    if value is None:
        return MUTED
    if value < 10:
        return TEMP_COLD
    if value > 25:
        return TEMP_HOT
    return ACCENT


def temperature_text(value):
    return "--°" if value is None else f"{value:.1f}°"


class Menu:

    ITEMS = (
        ("language", "language"),
        ("diagnostics", "diagnostics"),
        ("back", "back"),
    )

    def __init__(self):
        set_language(load_language())

        self.page = "home"
        self.index = 0
        self.language_index = 0
        self.status = None
        self.status_at = 0
        self.dirty = True

    def tick(self):
        if self.status == "saved":
            if ticks_diff(ticks_ms(), self.status_at) >= 2000:
                self.status = None
                self.dirty = True

    def handle(self, name, event):
        if self.status is not None:
            self.status = None
            self.dirty = True
        if self.page == "home":
            if name == "OK" and event == "LONG":
                self.page = "settings"
                self.index = 0
                self.dirty = True

            elif event == "SHORT":
                if name == "MINUS":
                    return -1
                if name == "PLUS":
                    return 1

            return 0

        if name == "MINUS" and event == "LONG":
            self.page = "home" if self.page == "settings" else "settings"
            self.status = None
            self.dirty = True
            return 0

        if event != "SHORT":
            return 0

        if self.page == "settings":
            if name == "MINUS":
                self.index = (self.index - 1) % len(self.ITEMS)
            elif name == "PLUS":
                self.index = (self.index + 1) % len(self.ITEMS)
            elif name == "OK":
                item = self.ITEMS[self.index][0]

                if item == "language":
                    self.page = "language"
                    codes = [code for code, _ in LANGUAGES]
                    self.language_index = codes.index(get_language())

                elif item == "diagnostics":
                    self.page = "diagnostics"

                elif item == "back":
                    self.page = "home"

        elif self.page == "language":
            count = len(LANGUAGES) + 1

            if name == "MINUS":
                self.language_index = (self.language_index - 1) % count

            elif name == "PLUS":
                self.language_index = (self.language_index + 1) % count

            elif name == "OK":
                if self.language_index == len(LANGUAGES):
                    self.page = "settings"

                else:
                    code = LANGUAGES[self.language_index][0]

                    if code == get_language():
                        self.page = "settings"

                    elif save_language(code):
                        set_language(code)
                        self.page = "settings"
                        self.status = "saved"
                        self.status_at = ticks_ms()
                    else:
                        self.status = "error"

        elif self.page == "diagnostics":
            if name == "OK":
                self.page = "settings"

        self.dirty = True
        return 0

    def render(self, display, temperature, percent, rpm,
               supply_temperature=None, heater_percent=None,
               co2=None, room_temperature=None):
        display.clear()

        temp = "--°C" if temperature is None else f"{temperature:.1f}°C"
        rpm_text = "--" if rpm is None else str(rpm)

        if self.page == "home":
            display.set_row(
                0, tr("manual"), color=ACCENT, divider=True,
            )

            display.set_dual(
                1, "EXT", temperature_text(temperature),
                "SUP", temperature_text(supply_temperature),
                left_color=temperature_color(temperature),
                right_color=temperature_color(supply_temperature),
            )

            display.set_pair(
                2, "HEAT",
                "--%" if heater_percent is None else f"{heater_percent}%",
                value_color=MUTED if heater_percent is None else ORANGE,
            )

            display.set_dual(
                3, "RPM", rpm_text,
                "PWM", f"{percent}%",
                right_color=ACCENT,
            )

            display.set_bar(4, percent)

            display.set_dual(
                5, "CO2", "---ppm" if co2 is None else f"{co2}ppm",
                "ROOM", temperature_text(room_temperature),
                left_color=MUTED if co2 is None else FOREGROUND,
                right_color=temperature_color(room_temperature),
                large=False,
            )

            display.set_row(
                6, "-       OK       +",
                color=MUTED, center=True, scale=1,
            )

        elif self.page == "settings":
            display.set_row(
                0, tr("settings"), color=ACCENT, divider=True,
            )

            for i, (key, icon) in enumerate(self.ITEMS):
                selected = i == self.index
                prefix = "> " if selected else "  "

                display.set_row(
                    i + 1, prefix + tr(key),
                    color=ACCENT if selected else FOREGROUND,
                    selected=selected,
                )

        elif self.page == "language":
            display.set_row(
                0, tr("language"), color=ACCENT, divider=True,
            )

            for i, (code, label) in enumerate(LANGUAGES):
                selected = i == self.language_index
                prefix = "> " if selected else "  "

                display.set_row(
                    i + 1, prefix + label,
                    color=ACCENT if selected else FOREGROUND,
                    selected=selected,
                )

            selected = self.language_index == len(LANGUAGES)

            display.set_row(
                5, ("> " if selected else "  ") + tr("back"),
                selected=selected,
            )

        elif self.page == "diagnostics":
            display.set_row(
                0, tr("diagnostics"), color=ACCENT, divider=True,
            )

            display.set_pair(1, tr("temperature"), temp)
            display.set_pair(2, "RPM", rpm_text)
            display.set_pair(3, "PWM", f"{percent}%")
            display.set_bar(4, percent)

            display.set_row(
                5, "> " + tr("back"),
                color=ACCENT, selected=True,
            )

        if self.page in ("settings", "language", "diagnostics"):
            display.set_row(
                6, "-       OK       +",
                color=MUTED, center=True, scale=1,
            )

        if self.status and self.page in ("settings", "language"):
            color = ACCENT if self.status == "saved" else ERROR
            display.set_row(6, tr(self.status), color=color, center=True)

        self.dirty = False
