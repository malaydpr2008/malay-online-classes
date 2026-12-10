"""021 US1: the editor's text becomes Telegram's own formatting, and nothing else gets through."""

import pytest

from telegram.markup import convert

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("typed", "sent"),
    [
        ("<p>Hello</p>", "Hello"),
        ("<p>One</p><p>Two</p>", "One\n\nTwo"),
        ("<p>One<br/>Two</p>", "One\nTwo"),
        ("<p>A <b>bold</b> and <i>soft</i> word</p>", "A <b>bold</b> and <i>soft</i> word"),
        ("<p><strong>a</strong><em>b</em><del>c</del></p>", "<b>a</b><i>b</i><s>c</s>"),
        ("<p>Bring:</p><ul><li>a pen</li><li>a book</li></ul>", "Bring:\n\n• a pen\n• a book"),
        ("<blockquote>Well said</blockquote>", "<blockquote>Well said</blockquote>"),
        ("<p></p><p>  </p>", ""),
        ("", ""),
        ("<p>5 &lt; 6 &amp; 7</p>", "5 &lt; 6 &amp; 7"),
        ("<p>कक्षा <b>९</b></p>", "कक्षा <b>९</b>"),
    ],
)
def test_the_formatting(typed, sent):
    assert convert(typed).html == sent


def test_links_become_full_addresses(settings):
    settings.SITE_URL = "https://example.in"
    assert convert('<p><a href="/courses">Courses</a></p>').html == (
        '<a href="https://example.in/courses">Courses</a>'
    )
    assert convert('<p><a href="https://a.in/?x=1&amp;y=2">a</a></p>').html == (
        '<a href="https://a.in/?x=1&amp;y=2">a</a>'
    )


def test_a_link_telegram_cannot_open_is_only_its_words():
    assert convert('<p><a href="mailto:a@b.in">Write</a> <b>us</b></p>').html == "Write <b>us</b>"
    assert convert('<p><a href="javascript:alert(1)">x</a></p>').html == "x"


def test_unknown_tags_are_dropped_and_their_text_is_escaped():
    found = convert("<p><script>alert(1)</script><u>under</u> &lt;b&gt;not bold&lt;/b&gt;</p>")
    assert "<script" not in found.html and "<u>" not in found.html
    assert "&lt;b&gt;not bold&lt;/b&gt;" in found.html


def test_the_length_is_counted_as_telegram_counts():
    assert convert("<p>abc</p>").length == 3
    assert convert("<p><b>a</b>&amp;</p>").length == 2  # no tags, no entities
    assert convert("<p>😀</p>").length == 2  # two UTF-16 units
