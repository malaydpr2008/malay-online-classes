"""Pure helpers: playlist ids from links, ISO-8601 durations, what counts as unavailable (R4)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, urlparse

PLAYLIST_ID = re.compile(r"^[A-Za-z0-9_-]{10,64}$")
# Watch later, liked videos, and auto-generated mixes can't be synced (not real playlists).
REFUSED_PREFIXES = ("WL", "LL", "RD", "UL")
DURATION = re.compile(
    r"^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+(?:\.\d+)?)S)?)?$"
)
YOUTUBE_HOSTS = {"youtube.com", "music.youtube.com", "youtube-nocookie.com"}
THUMBNAIL_SIZES = ("maxres", "standard", "high")
COUNTRY = "IN"


def playlist_id(text: str) -> str | None:
    """The id of a youtube.com/playlist?list=… or watch?…&list=… link, or a bare id."""
    text = (text or "").strip()
    candidate = text
    if "/" in text or "?" in text:
        parsed = urlparse(text if "://" in text else f"https://{text}")
        host = (parsed.hostname or "").lower().removeprefix("www.").removeprefix("m.")
        if host not in YOUTUBE_HOSTS and host != "youtu.be":
            return None
        candidate = (parse_qs(parsed.query).get("list") or [""])[0]
    if not PLAYLIST_ID.match(candidate) or candidate.startswith(REFUSED_PREFIXES):
        return None
    return candidate


def duration_seconds(value: str | None) -> float | None:
    """ISO-8601 duration (PT15M33S, P1DT2H) in seconds; None when missing or zero (live)."""
    match = DURATION.match(value or "")
    if not match or value in ("P", "PT"):
        return None
    parts = {k: float(v) for k, v in match.groupdict().items() if v}
    seconds = (
        parts.get("days", 0) * 86400
        + parts.get("hours", 0) * 3600
        + parts.get("minutes", 0) * 60
        + parts.get("seconds", 0)
    )
    return seconds or None


@dataclass(frozen=True)
class VideoState:
    """What the site needs from one YouTube video (contracts/youtube-api.md)."""

    youtube_id: str
    available: bool
    reason: str = ""  # why unavailable: missing, private, processing, not_embeddable, blocked
    upcoming: bool = False
    title: str = ""
    description: str = ""
    thumbnail: str = ""
    duration: float | None = None
    hi_title: str = ""
    hi_description: str = ""
    has_localizations: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


def best_thumbnail(snippet: dict[str, Any]) -> str:
    thumbnails = snippet.get("thumbnails") or {}
    for size in THUMBNAIL_SIZES:
        url = (thumbnails.get(size) or {}).get("url")
        if url:
            return str(url)
    return ""


def blocked_in_india(content: dict[str, Any]) -> bool:
    restriction = content.get("regionRestriction") or {}
    if COUNTRY in (restriction.get("blocked") or []):
        return True
    allowed = restriction.get("allowed")
    return allowed is not None and COUNTRY not in allowed


def video_state(youtube_id: str, resource: dict[str, Any] | None) -> VideoState:
    """Map a `videos.list` item (None when YouTube didn't return it) to a VideoState (R4)."""
    if resource is None:
        return VideoState(youtube_id, available=False, reason="missing")
    snippet = resource.get("snippet") or {}
    status = resource.get("status") or {}
    content = resource.get("contentDetails") or {}
    localizations = resource.get("localizations")
    hindi = (localizations or {}).get("hi") or {}
    duration = duration_seconds(content.get("duration"))
    upcoming = snippet.get("liveBroadcastContent") in ("upcoming", "live") or duration is None
    reason = ""
    if status.get("privacyStatus") == "private":
        reason = "private"
    elif status.get("uploadStatus") not in (None, "processed"):
        reason = "processing"
    elif status.get("embeddable") is False:
        reason = "not_embeddable"
    elif blocked_in_india(content):
        reason = "blocked"
    return VideoState(
        youtube_id=youtube_id,
        available=not reason,
        reason=reason,
        upcoming=upcoming and not reason,
        title=str(snippet.get("title") or "").strip(),
        description=str(snippet.get("description") or "").strip(),
        thumbnail=best_thumbnail(snippet),
        duration=duration,
        hi_title=str(hindi.get("title") or "").strip(),
        hi_description=str(hindi.get("description") or "").strip(),
        has_localizations=localizations is not None,
    )
