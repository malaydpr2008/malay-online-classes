"""The gallery's public data (017 research R4, contracts/blocks.md § #36).

Read only from the **live** `InstituteGalleryPage`, in the request language with English
fallback. A film whose video can't play (a library video not ready, a bad link) is left out.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from cms.paths import DEFAULT_LANGUAGE, canonical_path

from .content import INSTITUTE_PROGRAMS, program_label
from .models import InstituteGalleryPage

EMPTY: dict[str, Any] = {"collections": [], "programs": [], "gallery_href": None}


def live_gallery(language: str) -> InstituteGalleryPage | None:
    pages = InstituteGalleryPage.objects.live().public().select_related("locale")
    found = pages.filter(locale__language_code=language).first()
    if found is None and language != DEFAULT_LANGUAGE:
        found = pages.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    if found is None or not found.get_parent().live:
        return None
    return found


def _items(stream: Any) -> list[dict[str, Any]]:
    return [child.block.get_api_representation(child.value) for child in stream]


def _playable(film: dict[str, Any]) -> bool:
    return bool(film.get("video") or film.get("video_id"))


def collections_of(page: InstituteGalleryPage) -> list[dict[str, Any]]:
    photos = [item for item in _items(page.photos) if item["image"] is not None]
    work = [item for item in _items(page.student_work) if item["image"] is not None]
    films = [film for film in _items(page.films) if _playable(film)]
    found = [("photos", photos), ("work", work), ("films", films)]
    return [{"kind": kind, "items": items} for kind, items in found if items]


def gallery_payload(language: str, count: int | None) -> dict[str, Any]:
    """`collections`, `programs`, `gallery_href`; `count=None` = every item (the gallery page)."""
    page = live_gallery(language)
    if page is None:
        return dict(EMPTY)
    collections = collections_of(page)
    if count is not None:
        collections = [{**c, "items": c["items"][:count]} for c in collections]
    work: list[dict[str, Any]] = next((c["items"] for c in collections if c["kind"] == "work"), [])
    counts = Counter(item["program"] for item in work if item["program"])
    programs = [
        {"key": key, "label": program_label(key, language) or key, "count": counts[key]}
        for key in INSTITUTE_PROGRAMS
        if counts[key]
    ]
    return {
        "collections": collections,
        "programs": programs if len(programs) >= 2 else [],
        "gallery_href": canonical_path(page) if count is not None and collections else None,
    }


def gallery_block(language: str) -> dict[str, Any]:
    """The gallery page's own #36 block: every item, no "See full gallery" (contracts/site-api)."""
    payload = gallery_payload(language, None)
    return {
        "type": "institute_gallery",
        "id": "institute-gallery",
        "value": {
            "heading": "",
            "count": max([len(c["items"]) for c in payload["collections"]] or [0]),
            "options": {
                "theme": "default",
                "spacing": "md",
                "width": "default",
                "anchor_id": "",
                "visible_on": "all",
            },
            **payload,
        },
    }
