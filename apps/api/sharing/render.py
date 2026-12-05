"""Draw a 1200x630 preview card with Pillow + Raqm (slice 008, research R1).

Layout: navy brand frame with a subject-colour strip, a badge chip ("Course · Free"), the title in
up to three lines (then an ellipsis), the site mark at the bottom, and the cover or poster on the
right when there is one. Text is split into script runs: Devanagari is drawn with Noto Sans
Devanagari, everything else with Inter, on a shared baseline (Pillow has no font fallback).
"""

from __future__ import annotations

import io
import re
from functools import cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps, features

from .cards import FREE, HEIGHT, SITE_NAME, WIDTH, Card

FONTS = Path(__file__).resolve().parent / "fonts"
NAVY = "#0B1B3F"
INK = "#FFFFFF"
MUTED = "#C7D0E5"
SAFFRON = "#F59E0B"
COLOURS = {
    "navy": SAFFRON,  # a navy strip would vanish on the navy frame: brand accent instead
    "saffron": SAFFRON,
    "emerald": "#10B981",
    "sky": "#0EA5E9",
    "rose": "#F43F5E",
    "violet": "#8B5CF6",
}
QUALITY = 82
MARGIN = 72
PICTURE_BOX = (700, 120, 1128, 510)  # left, top, right, bottom
TITLE_SIZES = (68, 60, 52)  # the largest size that fits in three lines wins
MAX_LINES = 3

_MATHS = re.compile(r"\\\(.*?\\\)")


def _is_devanagari(ch: str) -> bool:
    code = ord(ch)
    return 0x0900 <= code <= 0x097F or 0xA8E0 <= code <= 0xA8FF or 0x1CD0 <= code <= 0x1CFF


def _drawable(ch: str) -> bool:
    """Characters our two fonts have. Everything else (emoji, symbols) is dropped, never a box."""
    code = ord(ch)
    return (
        code < 0x0250  # Latin, Latin-1, Latin Extended-A/B
        or 0x2000 <= code <= 0x206F  # punctuation: dashes, quotes, ellipsis
        or 0x20A0 <= code <= 0x20CF  # currency (₹)
        or code in (0x200C, 0x200D)  # ZWNJ/ZWJ shape Devanagari conjuncts
        or _is_devanagari(ch)
    )


def clean_title(title: str) -> str:
    """Drop inline maths `\\( … \\)` and undrawable characters; collapse spaces."""
    text = _MATHS.sub(" ", title)
    text = "".join(ch for ch in text if _drawable(ch) and ch not in "\r\n\t")
    return re.sub(r"\s+", " ", text).strip()


def layout_engine() -> Any:
    return ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC


@cache
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size, layout_engine=layout_engine())


def fonts_for(
    size: int, bold: bool = True
) -> tuple[ImageFont.FreeTypeFont, ImageFont.FreeTypeFont]:
    weight = "Bold" if bold else "Regular"
    return font(f"Inter-{weight}.ttf", size), font(f"NotoSansDevanagari-{weight}.ttf", size)


def runs(text: str) -> list[tuple[str, bool]]:
    """Split into (text, is_devanagari) runs. Spaces join the run they follow; other punctuation is
    drawn with Inter (Noto Sans Devanagari lacks some, e.g. the middle dot)."""
    result: list[tuple[str, bool]] = []
    for ch in text:
        deva = _is_devanagari(ch) or (ch in "‌‍" and bool(result) and result[-1][1])
        if result and (ch == " " or result[-1][1] == deva):
            result[-1] = (result[-1][0] + ch, result[-1][1])
        else:
            result.append((ch, deva))
    return result


def text_width(draw: ImageDraw.ImageDraw, text: str, size: int, bold: bool = True) -> float:
    latin, deva = fonts_for(size, bold)
    return sum(draw.textlength(part, font=deva if d else latin) for part, d in runs(text))


def draw_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    size: int,
    fill: str,
    bold: bool = True,
) -> float:
    """Draw mixed-script text on one baseline; returns the x after the text."""
    latin, deva = fonts_for(size, bold)
    x, baseline = xy
    for part, is_deva in runs(text):
        face = deva if is_deva else latin
        draw.text((x, baseline), part, font=face, fill=fill, anchor="ls")
        x += draw.textlength(part, font=face)
    return x


def wrap(draw: ImageDraw.ImageDraw, text: str, size: int, width: float) -> tuple[list[str], bool]:
    """Greedy word wrap; returns (lines, fits) where fits is False when it needs > MAX_LINES."""
    lines: list[str] = []
    current = ""
    for word in text.split(" "):
        candidate = f"{current} {word}".strip()
        if not current or text_width(draw, candidate, size) <= width:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    # a single word wider than the box (rare) counts as not fitting at this size
    fits = len(lines) <= MAX_LINES and all(text_width(draw, ln, size) <= width for ln in lines)
    return lines, fits


def fit_title(draw: ImageDraw.ImageDraw, text: str, width: float) -> tuple[list[str], int]:
    for size in TITLE_SIZES:
        lines, fits = wrap(draw, text, size, width)
        if fits:
            return lines, size
    size = TITLE_SIZES[-1]
    lines, _ = wrap(draw, text, size, width)
    kept = lines[:MAX_LINES]
    last = kept[-1]
    while last and text_width(draw, f"{last}…", size) > width:
        last = last[:-1].rstrip()
    kept[-1] = f"{last}…"
    return kept, size


def _picture(image: Any, box: tuple[int, int, int, int]) -> Image.Image | None:
    width, height = box[2] - box[0], box[3] - box[1]
    try:
        with image.open_file() as handle:
            source = Image.open(handle)
            source.load()
    except Exception:
        return None  # a missing original never breaks the card
    picture = ImageOps.fit(source.convert("RGB"), (width, height), Image.Resampling.LANCZOS)
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width, height), radius=24, fill=255)
    picture.putalpha(mask)
    return picture


def render(card: Card) -> bytes:
    canvas = Image.new("RGB", (WIDTH, HEIGHT), NAVY)
    draw = ImageDraw.Draw(canvas)
    accent = COLOURS.get(card.colour, SAFFRON)

    # brand frame: subject strip on top, a thin accent line at the bottom edge
    draw.rectangle((0, 0, WIDTH, 14), fill=accent)
    draw.rectangle((0, HEIGHT - 6, WIDTH, HEIGHT), fill=SAFFRON)

    picture = _picture(card.picture, PICTURE_BOX) if card.picture is not None else None
    right = PICTURE_BOX[0] - 48 if picture else WIDTH - MARGIN
    if picture:
        canvas.paste(picture, PICTURE_BOX[:2], picture)
        # a thin frame keeps dark covers (navy on navy) visible
        frame = (PICTURE_BOX[0] - 3, PICTURE_BOX[1] - 3, PICTURE_BOX[2] + 3, PICTURE_BOX[3] + 3)
        draw.rounded_rectangle(frame, radius=27, outline=MUTED, width=3)

    # badge chip ("Course · Free")
    top = 92
    if card.badge:
        label = card.badge
        if card.free:
            label += f" · {FREE.get(card.locale, FREE['en'])}"
        size = 28
        chip_w = text_width(draw, label, size) + 40
        draw.rounded_rectangle((MARGIN, top, MARGIN + chip_w, top + 52), radius=26, fill=accent)
        draw_text(draw, (MARGIN + 20, top + 36), label, size, NAVY)
        top += 52 + 40

    # title
    title = clean_title(card.title) or SITE_NAME
    lines, size = fit_title(draw, title, right - MARGIN)
    line_height = int(size * 1.32)
    baseline = top + size
    for line in lines:
        draw_text(draw, (MARGIN, baseline), line, size, INK)
        baseline += line_height

    # byline (article authors), when it fits above the site mark
    mark_y = HEIGHT - MARGIN - 44
    if card.byline and baseline + 8 < mark_y - 24:
        byline, _ = wrap(draw, clean_title(card.byline), 30, right - MARGIN)
        if byline:
            draw_text(draw, (MARGIN, baseline + 8), byline[0], 30, MUTED, bold=False)

    # site mark
    draw.rounded_rectangle((MARGIN, mark_y, MARGIN + 44, mark_y + 44), radius=10, fill=SAFFRON)
    draw_text(draw, (MARGIN + 10, mark_y + 34), "M", 32, NAVY)
    draw_text(draw, (MARGIN + 60, mark_y + 32), SITE_NAME, 28, MUTED, bold=False)

    out = io.BytesIO()
    canvas.save(out, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    return out.getvalue()
