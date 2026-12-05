"""Translation manager supporting live RO / EN switching."""

from __future__ import annotations

from app.i18n.en import EN
from app.i18n.ro import RO

TRANSLATIONS: dict[str, dict[str, str]] = {
    "ro": RO,
    "en": EN,
}


class Translator:
    """Simple stateful translator shared across UI and Matplotlib renderers."""

    def __init__(self, lang: str = "ro") -> None:
        self._lang = lang if lang in TRANSLATIONS else "en"

    @property
    def lang(self) -> str:
        return self._lang

    def set_lang(self, lang: str) -> None:
        if lang in TRANSLATIONS:
            self._lang = lang

    def t(self, key: str, **kwargs: object) -> str:
        table = TRANSLATIONS.get(self._lang, EN)
        text = table.get(key, EN.get(key, key))
        if kwargs:
            return text.format(**kwargs)
        return text


__all__ = ["EN", "RO", "TRANSLATIONS", "Translator"]
