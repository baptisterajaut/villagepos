"""Tests for the i18n translation system."""
from i18n import load_translations, translate


def test_load_french():
    """French translations load and contain expected keys."""
    translations = load_translations("fr")
    assert "app.title" in translations
    assert translations["app.title"] == "VillagePOS"


def test_load_english():
    """English translations load and contain expected keys."""
    translations = load_translations("en")
    assert translations["app.title"] == "VillagePOS"


def test_translate_french():
    """translate() returns the correct French string for a known key."""
    translations = load_translations("fr")
    assert translate(translations, "nav.admin") == "Administration"


def test_translate_missing_key():
    """translate() returns the key itself when no translation exists."""
    translations = load_translations("fr")
    assert translate(translations, "nonexistent.key") == "nonexistent.key"
