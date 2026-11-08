"""Card drawing (slice 008, FR-002, FR-005, research R1)."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from django.conf import settings
from PIL import Image, ImageChops, ImageDraw, ImageStat, features

from sharing import render
from sharing.cards import Card

GOLDEN = Path(__file__).resolve().parent / "golden" / "hi-title.png"
HINDI = "बीजगणित की मूल बातें — क्षत्रिय, प्रश्न, कृषि, द्वार"


def needs_raqm() -> None:
    """Hindi shaping needs Raqm: required in CI and production, skipped on a dev host without it."""
    if features.check("raqm"):
        return
    if getattr(settings, "REQUIRE_RAQM", False):
        pytest.fail("Raqm is required here (REQUIRE_RAQM) but Pillow can't load libraqm")
    pytest.skip("libraqm is not installed on this host")


def card(**fields) -> Card:
    values = {"kind": "course", "key": "k", "locale": "en", "title": "Algebra basics"}
    return Card(**{**values, "badge": "Course", **fields})


def decode(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data))
    image.load()
    return image


def test_card_is_a_small_1200_by_630_jpeg():
    data = render.render(card())
    image = decode(data)
    assert (image.format, image.size) == ("JPEG", (1200, 630))
    assert len(data) < 300_000  # WhatsApp drops large preview images


def test_long_titles_wrap_to_three_lines_then_ellipsis():
    draw = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    words = " ".join(["Understanding"] * 40)
    lines, size = render.fit_title(draw, words, 1056)
    assert len(lines) == 3 and lines[-1].endswith("…")
    assert size == render.TITLE_SIZES[-1]
    assert all(render.text_width(draw, line, size) <= 1056 for line in lines)


def test_short_titles_use_the_largest_size():
    draw = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lines, size = render.fit_title(draw, "Algebra basics", 1056)
    assert (lines, size) == (["Algebra basics"], render.TITLE_SIZES[0])


def test_emoji_and_maths_are_dropped_never_boxes():
    assert render.clean_title("Fractions 🍕 made easy ✨") == "Fractions made easy"
    assert render.clean_title(r"Solve \( x^2 = 4 \) quickly") == "Solve quickly"
    assert render.clean_title("₹100 — “quotes” …") == "₹100 — “quotes” …"


def test_mixed_scripts_split_into_runs():
    assert render.runs("Class 10 गणित (Maths)") == [
        ("Class 10 ", False),
        ("गणित ", True),
        ("(Maths)", False),
    ]
    assert render.runs("क्षत्रिय") == [("क्षत्रिय", True)]


def test_picture_is_drawn_on_the_right(db):
    from django.core.files.images import ImageFile
    from wagtail.images.models import Image as WagtailImage

    buffer = io.BytesIO()
    Image.new("RGB", (800, 600), (200, 30, 30)).save(buffer, "PNG")
    red = WagtailImage.objects.create(title="red", file=ImageFile(buffer, name="red.png"))
    with_picture = decode(render.render(card(picture=red)))
    without = decode(render.render(card()))
    box = render.PICTURE_BOX
    diff = ImageChops.difference(with_picture.crop(box), without.crop(box))
    assert max(ImageStat.Stat(diff).mean) > 5


def test_missing_picture_file_still_renders():
    class Broken:
        pk = 1
        file_hash = "x"

        def open_file(self):
            raise FileNotFoundError

    assert decode(render.render(card(picture=Broken()))).size == (1200, 630)


def test_hindi_title_is_shaped_like_the_golden_image():
    """Conjuncts and pre-base vowel signs (ि) must be shaped; satori got them wrong (R1 spike).
    Regenerate after a deliberate drawing change: `python manage.py og_check --golden`."""
    needs_raqm()
    image = decode(render.render(card(title=HINDI, locale="hi", badge="कोर्स"))).convert("L")
    golden = Image.open(GOLDEN).convert("L")
    diff = ImageStat.Stat(ImageChops.difference(image, golden)).mean[0]
    assert diff < 2.0, f"Hindi card differs from the golden image (mean diff {diff:.2f})"
