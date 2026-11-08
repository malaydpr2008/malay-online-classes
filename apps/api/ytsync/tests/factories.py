"""Builders for YouTube sync tests."""

from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from courses.models import LessonPage
from ytsync import sync
from ytsync.client import FixtureTransport, YouTubeClient
from ytsync.models import PlaylistLink

PL = "PLmocDemo01"


def staff(role: str, email: str | None = None, language: str = "en") -> Any:
    email = email or f"{role.replace(' ', '').lower()}@x.com"
    user = get_user_model().objects.create_user(email=email, password="pw-123456789",
                                                preferred_language=language)  # fmt: skip
    user.groups.add(Group.objects.get(name=role))
    user.refresh_from_db()
    return user


def make_link(
    *, chapter: Any = None, course: Any = None, user: Any = None, **extra: Any
) -> PlaylistLink:
    return PlaylistLink.objects.create(
        playlist_id=extra.pop("playlist_id", PL), chapter=chapter, course=course,
        linked_by=user, **extra,
    )  # fmt: skip


def client(variant: str = "") -> YouTubeClient:
    return YouTubeClient(FixtureTransport(variant))


def run(link: PlaylistLink, variant: str = "", **kwargs: Any) -> Any:
    link.refresh_from_db()
    given = kwargs.pop("client", None)
    return sync.run(link, client=given or client(variant), **kwargs)


class Generated:
    """A playlist of `count` made-up videos, served like the API (volume and quota tests)."""

    def __init__(
        self, playlist: str = "PLgenerated01", count: int = 200, prefix: str = "g"
    ) -> None:
        self.playlist = playlist
        width = 11 - len(prefix)  # YouTube ids are 11 characters
        self.ids = [f"{prefix}{n:0{width}d}" for n in range(count)]

    def client(self) -> YouTubeClient:
        return YouTubeClient(self)

    def get(self, method: str, params: dict[str, str]) -> tuple[int, dict[str, Any]]:
        if method == "playlists":
            return 200, {"items": [{"id": self.playlist, "snippet": {"title": self.playlist},
                                    "status": {"privacyStatus": "unlisted"}}]}  # fmt: skip
        if method == "playlistItems":
            page = int(params.get("pageToken", "p0")[1:])
            chunk = self.ids[page * 50 : page * 50 + 50]
            body: dict[str, Any] = {"items": [{"contentDetails": {"videoId": v}} for v in chunk]}
            if page * 50 + 50 < len(self.ids):
                body["nextPageToken"] = f"p{page + 1}"
            return 200, body
        items = [
            {"id": v, "snippet": {"title": f"Video {v}", "description": f"About {v}",
                                  "liveBroadcastContent": "none", "thumbnails": {}},
             "contentDetails": {"duration": "PT5M"},
             "status": {"privacyStatus": "public", "uploadStatus": "processed", "embeddable": True}}
            for v in params["id"].split(",")
        ]  # fmt: skip
        return 200, {"items": items}


def lessons(parent: Any) -> list[LessonPage]:
    return list(LessonPage.objects.descendant_of(parent).filter(locale__language_code="en")
                .order_by("path"))  # fmt: skip


def publish(lesson: LessonPage) -> LessonPage:
    lesson = LessonPage.objects.get(pk=lesson.pk)
    lesson.get_latest_revision().publish()
    return LessonPage.objects.get(pk=lesson.pk)
