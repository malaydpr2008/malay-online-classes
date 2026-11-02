"""FR-007 / research R14: rich text is sanitised and internal links follow the language."""

import pytest

from cms.richtext import plain_text, render_rich_text

from .factories import build_site

pytestmark = pytest.mark.django_db


def test_disallowed_markup_is_removed():
    html = render_rich_text(
        '<p style="color:red" onclick="x()">Hi <script>alert(1)</script><img src=x onerror=y>'
        '<a href="javascript:alert(1)">bad</a> <b>bold</b></p><iframe src="//evil"></iframe>'
    )
    assert "script" not in html and "onclick" not in html and "style" not in html
    assert "<img" not in html and "<iframe" not in html and "javascript:" not in html
    assert "<b>bold</b>" in html


def test_external_links_get_noopener():
    html = render_rich_text('<p><a href="https://example.com">x</a></p>')
    assert 'href="https://example.com"' in html
    assert 'rel="noopener noreferrer"' in html


def test_internal_page_links_use_the_canonical_path_per_language():
    site = build_site()
    source = f'<p><a linktype="page" id="{site["privacy"].pk}">Privacy</a></p>'
    assert 'href="/legal/privacy"' in render_rich_text(source, "en")
    assert 'href="/hi/legal/privacy"' in render_rich_text(source, "hi")
    # a Hindi page id resolves to the same canonical path
    hindi_source = f'<p><a linktype="page" id="{site["hi_privacy"].pk}">x</a></p>'
    assert 'href="/hi/legal/privacy"' in render_rich_text(hindi_source, "hi")


def test_link_to_a_deleted_page_is_harmless():
    assert 'href="#"' in render_rich_text('<p><a linktype="page" id="999999">gone</a></p>', "en")


def test_plain_text_for_json_ld():
    assert plain_text("<p>Fees &amp; <b>dates</b></p>") == "Fees & dates"
