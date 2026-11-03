"""Reading time of article lessons (FR-008, research R4)."""

from __future__ import annotations

import math
from collections.abc import Iterator
from typing import Any

from django.utils.html import strip_tags
from wagtail import blocks

# words per minute; Devanagari prose is read more slowly than English
WORDS_PER_MINUTE = {"en": 200, "hi": 150}


def _text(block: blocks.Block, value: Any) -> Iterator[str]:
    """Readable text of a block value: rich text and text fields; not options or choices."""
    if value is None:
        return
    if isinstance(block, blocks.StreamBlock):
        for child in value:
            yield from _text(child.block, child.value)
    elif isinstance(block, blocks.ListBlock):
        for item in value:
            yield from _text(block.child_block, item)
    elif isinstance(block, blocks.StructBlock):
        for name, child in block.child_blocks.items():
            if name != "options":
                yield from _text(child, value.get(name))
    elif isinstance(block, blocks.RichTextBlock):
        yield strip_tags(getattr(value, "source", "") or "")
    elif isinstance(block, (blocks.CharBlock, blocks.TextBlock)):
        yield str(value)


def stream_text(stream: Any) -> str:
    """All readable text of a StreamField value."""
    if not stream:
        return ""
    return " ".join(_text(stream.stream_block, stream))


def minutes(text: str, language: str) -> int:
    """Rounded up to the minute, at least 1."""
    words = len(text.split())
    return max(1, math.ceil(words / WORDS_PER_MINUTE.get(language, 200)))
