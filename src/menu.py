from i18n import LANGUAGES, tr, get_language, set_language
from settings import load_language, save_language
from display import ACCENT, ORANGE, MUTED, ERROR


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
        self.dirty = True

    def handle(self, name, event):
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

                    if save_language(code):
                        set_language(code)
                        self.page = "settings"
                        self.status = "saved"
                    else:
                        self.status = "error"

        elif self.page == "diagnostics":
            if name == "OK":
                self.page = "settings"

        self.dirty = True
        return 0

    def render(self, display, temperature, percent, rpm):
        display.clear()

        temp = "--°C" if temperature is None else f"{temperature:.1f}°C"
        rpm_text = "--" if rpm is None else str(rpm)

        if self.page == "home":
            display.set_row(0, tr("manual"), color=ACCENT, center=True)
            display.set_row(1, tr("temperature"), "temperature",
                            icon_color=ORANGE)
            display.set_row(2, temp, color=ACCENT, center=True)
            display.set_row(3, tr("fan_speed"), "fan", icon_color=ACCENT)
            display.set_row(4, f"PWM {percent}%", center=True)
            display.set_row(5, f"RPM {rpm_text}", center=True)
            display.set_row(6, tr("settings"), "settings", color=MUTED)

        elif self.page == "settings":
            display.set_row(0, tr("settings"), color=ACCENT, center=True)

            for i, (key, icon) in enumerate(self.ITEMS):
                display.set_row(i + 1, tr(key), icon,
                                selected=(i == self.index))

        elif self.page == "language":
            display.set_row(0, tr("language"), color=ACCENT, center=True)

            for i, (code, label) in enumerate(LANGUAGES):
                display.set_row(i + 1, label, "language",
                                selected=(i == self.language_index))

            display.set_row(5, tr("back"), "back",
                            selected=(self.language_index == len(LANGUAGES)))

        elif self.page == "diagnostics":
            display.set_row(0, tr("diagnostics"), color=ACCENT, center=True)
            display.set_row(1, tr("temperature"), "temperature")
            display.set_row(2, temp, center=True)
            display.set_row(3, f"PWM {percent}%", "fan")
            display.set_row(4, f"RPM {rpm_text}", "diagnostics")
            display.set_row(6, tr("back"), "back", selected=True)

        if self.status and self.page in ("settings", "language"):
            color = ACCENT if self.status == "saved" else ERROR
            display.set_row(6, tr(self.status), color=color, center=True)

        self.dirty = False
