import lang_en
import lang_ru
import lang_lv
import lang_ltg

DEFAULT_LANGUAGE = "en"

LANGUAGES = (
    ("en", "English"),
    ("ru", "Русский"),
    ("lv", "Latviešu"),
    ("ltg", "Latgalīšu"),
)

TRANSLATIONS = {
    "en": lang_en.TEXT,
    "ru": lang_ru.TEXT,
    "lv": lang_lv.TEXT,
    "ltg": lang_ltg.TEXT,
}

_current_language = DEFAULT_LANGUAGE


def set_language(code):
    global _current_language

    if code not in TRANSLATIONS:
        return False

    _current_language = code
    return True


def get_language():
    return _current_language


def tr(key):
    return TRANSLATIONS[_current_language].get(
        key, lang_en.TEXT.get(key, key)
    )
