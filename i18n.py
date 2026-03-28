"""Simple JSON-based i18n module for VillagePOS."""
import json
import os

_cache: dict[str, dict] = {}


def load_translations(lang: str, use_cache: bool = True) -> dict:
    """Load and cache translations for the given language code."""
    if use_cache and lang in _cache:
        return _cache[lang]
    path = os.path.join(os.path.dirname(__file__), "static", "lang", f"{lang}.json")
    with open(path, encoding="utf-8") as f:
        _cache[lang] = json.load(f)
    return _cache[lang]


def translate(translations: dict, key: str) -> str:
    """Return the translation for key, or key itself if not found."""
    return translations.get(key, key)
