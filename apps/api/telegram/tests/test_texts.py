"""Every bot text exists in both languages with the same placeholders (FR-025)."""

import string

import pytest

from telegram import texts


def fields(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


@pytest.mark.parametrize("key", sorted(texts.TEXTS))
def test_both_languages_say_the_same_thing(key):
    english, hindi = texts.TEXTS[key]
    assert english != hindi
    assert any("ऀ" <= char <= "ॿ" for char in hindi)
    assert fields(english) == fields(hindi)
    for command in ("/start", "/stop", "/disconnect"):
        assert (command in english) == (command in hindi)


def test_buttons_and_commands_have_both_languages():
    for pairs in (texts.BUTTONS, texts.COMMANDS):
        for english, hindi in pairs.values():
            assert english and any("ऀ" <= char <= "ॿ" for char in hindi)


def test_a_name_with_braces_does_not_break_the_text():
    assert "{oops}" in texts.text("connected", "en", account="{oops}")


def test_hindi_readers_get_hindi_addresses(settings):
    settings.SITE_URL = "https://example.in"
    assert texts.site_url("/me", "hi") == "https://example.in/hi/me"
    assert texts.site_url("/me", "en") == "https://example.in/me"
