from esp32 import NVS

LANGUAGE_CODES = ("en", "ru", "lv", "ltg")


def load_language():
    try:
        storage = NVS("ventilation")
        index = storage.get_i32("language")

        if 0 <= index < len(LANGUAGE_CODES):
            return LANGUAGE_CODES[index]

    except OSError:
        pass

    return "en"


def save_language(code):
    if code not in LANGUAGE_CODES:
        return False

    index = LANGUAGE_CODES.index(code)

    try:
        storage = NVS("ventilation")

        try:
            if storage.get_i32("language") == index:
                return True
        except OSError:
            pass

        storage.set_i32("language", index)
        storage.commit()
        return True

    except OSError:
        return False
