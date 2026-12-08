"""Every public read of content, registered for the "no lost content" guard (slice 018d R9).

Each `Case` reads one public endpoint the way the website does, for one reader language, and
reports which items it returned and in which language each was shown. The guard
(`core/tests/test_no_lost_content.py`) builds an English-only and a Hindi-only item of the case's
kind and fails when a read loses either of them for either reader.

**Adding a public read?** Register it here (and list its URL names in `endpoints`), or the URL check
in the guard fails. A read that serves no content (session, health…) goes in `NOT_CONTENT` there.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from django.test import Client

# identity (path, slug or "course/lesson") → shown language, or None when the payload doesn't say
Shown = dict[str, str | None]


@dataclass(frozen=True)
class Case:
    name: str
    kind: str  # page · course · lesson · question · article · subject · path · share
    read: Callable[[Client, str, list[str]], Shown]
    endpoints: tuple[str, ...] = ()
    pending: str = ""  # the story that fixes it; the guard marks the case xfail(strict) meanwhile
    notes: str = field(default="", compare=False)


def _get(client: Client, url: str, language: str, **params: Any) -> Any:
    response = client.get(url, {"locale": language, **params})
    return response.json() if response.status_code == 200 else None


def _one(client: Client, url: str, language: str, identity: str, **params: Any) -> Shown:
    data = _get(client, url, language, **params)
    return {identity: data.get("content_locale")} if data else {}


def _cards(data: Any, key: str = "slug") -> Shown:
    rows = (data or {}).get("results", []) if isinstance(data, dict) else (data or [])
    return {row[key]: row.get("content_locale") for row in rows}


def cms_page(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for path in identities:
        found |= _one(client, "/api/v1/cms/pages/resolve/", language, path, path=path)
    return found


def catalog(client: Client, language: str, identities: list[str]) -> Shown:
    return _cards(_get(client, "/api/v1/courses/", language))


def course_detail(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for slug in identities:
        found |= _one(client, f"/api/v1/courses/{slug}/", language, slug)
    return found


def lesson_detail(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for identity in identities:
        course, lesson = identity.split("/")
        data = _get(client, f"/api/v1/courses/{course}/lessons/{lesson}/", language)
        if data:
            found[identity] = data["lesson"].get("content_locale")
    return found


def questions_list(client: Client, language: str, identities: list[str]) -> Shown:
    return _cards(_get(client, "/api/v1/questions/", language, page_size=100))


def question_detail(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for slug in identities:
        found |= _one(client, f"/api/v1/questions/{slug}/", language, slug)
    return found


CASES: list[Case] = [
    Case("cms_page_by_path", "page", cms_page, ("cms-page-resolve",), pending="018d US1"),
    Case("catalog", "course", catalog, ("courses-catalog",), pending="018d US1"),
    Case("course_detail", "course", course_detail, ("courses-detail",), pending="018d US1"),
    Case("lesson_detail", "lesson", lesson_detail, ("courses-lesson",), pending="018d US1"),
    Case("questions_list", "question", questions_list, ("questions-list",), pending="018d US2"),
    Case("question_detail", "question", question_detail, ("questions-detail",), pending="018d US2"),
]
