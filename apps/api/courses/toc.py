"""Table of contents for the lesson reader (research R8).

Headings get stable ids from their text when the lesson is served; the same pass returns the TOC,
so links and ids always match.
"""

from __future__ import annotations

import re
from html import unescape
from typing import Any

from django.utils.text import slugify

_HEADING = re.compile(r"<(h[23])>(.*?)</\1>", re.DOTALL)
_TAGS = re.compile(r"<[^>]+>")


def _heading_id(text: str, seen: set[str], index: int) -> str:
    base = slugify(text, allow_unicode=True)[:60].strip("-") or f"section-{index}"
    candidate, n = base, 2
    while candidate in seen:
        candidate, n = f"{base}-{n}", n + 1
    seen.add(candidate)
    return candidate


def add_heading_ids(body: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Give h2/h3 in the lesson's rich-text blocks ids, in place; return the TOC entries."""
    seen: set[str] = set()
    entries: list[dict[str, Any]] = []

    def replace(match: re.Match[str]) -> str:
        tag, inner = match.group(1), match.group(2)
        text = " ".join(unescape(_TAGS.sub("", inner)).split())
        heading_id = _heading_id(text, seen, len(entries) + 1)
        entries.append({"id": heading_id, "text": text, "level": int(tag[1])})
        return f'<{tag} id="{heading_id}">{inner}</{tag}>'

    for block in body:
        if block.get("type") == "rich_text" and isinstance(block.get("value"), dict):
            html = block["value"].get("body") or ""
            block["value"]["body"] = _HEADING.sub(replace, html)
    return entries
