"""Read-only YouTube Data API v3 client: three calls, unit counting, error mapping (R2, R3).

`get_client()` returns a live client with `YOUTUBE_API_KEY`, or one reading the recorded responses
in `ytsync/fixtures/` when `YOUTUBE_FIXTURES` is on (dev, CI, seeds; never production).
"""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Protocol

import requests
from django.conf import settings

BASE_URL = "https://www.googleapis.com/youtube/v3/"
TIMEOUT = 10
RETRY_DELAYS = (1, 4)
PAGE = 50
FIXTURES = Path(__file__).resolve().parent / "fixtures"

KEY_REASONS = {"keyInvalid", "keyExpired", "accessNotConfigured", "forbidden", "ipRefererBlocked"}
QUOTA_REASONS = {"quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"}
UNREADABLE_REASONS = {"playlistItemsNotAccessible", "playlistNotFound", "playlistForbidden"}


class YouTubeError(Exception):
    """kind: no_key · key_rejected · quota · unreadable · outage (contracts/youtube-api.md)."""

    def __init__(self, kind: str, message: str = "") -> None:
        super().__init__(message or kind)
        self.kind = kind
        self.message = message or kind


class Transport(Protocol):
    def get(self, method: str, params: dict[str, str]) -> tuple[int, dict[str, Any]]: ...


class LiveTransport:
    def __init__(self, key: str, session: requests.Session | None = None) -> None:
        self.key = key
        self.session = session or requests.Session()

    def get(self, method: str, params: dict[str, str]) -> tuple[int, dict[str, Any]]:
        last: Exception | None = None
        for attempt in range(len(RETRY_DELAYS) + 1):
            try:
                response = self.session.get(
                    BASE_URL + method, params={**params, "key": self.key}, timeout=TIMEOUT
                )
            except requests.RequestException as error:
                last = error
            else:
                if response.status_code < 500:
                    try:
                        return response.status_code, response.json()
                    except ValueError:
                        return response.status_code, {}
                last = YouTubeError("outage", f"YouTube answered {response.status_code}")
            if attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
        raise YouTubeError("outage", f"YouTube is not answering ({last})")


class FixtureTransport:
    """Recorded responses: `{variant}/{method}/{key}.json`, falling back to `base/`.

    playlistItems pages are `{playlistId}.page{n}.json` after the first; a videos file holding
    `null` means YouTube doesn't return that video; `{"__status": 403, ...}` is an error body.
    """

    def __init__(self, variant: str = "", root: Path = FIXTURES) -> None:
        self.variant = variant or "base"
        self.root = root

    def _load(self, method: str, key: str) -> Any:
        for folder in dict.fromkeys((self.variant, "base")):
            path = self.root / folder / method / f"{key}.json"
            if path.exists():
                return json.loads(path.read_text(encoding="utf-8"))
        return ...

    def _answer(self, body: Any) -> tuple[int, dict[str, Any]]:
        if isinstance(body, dict) and "__status" in body:
            return int(body["__status"]), {k: v for k, v in body.items() if k != "__status"}
        return 200, body

    def get(self, method: str, params: dict[str, str]) -> tuple[int, dict[str, Any]]:
        if method == "playlists":
            body = self._load(method, params["id"])
            return self._answer({"items": []} if body is ... else body)
        if method == "playlistItems":
            token = params.get("pageToken", "")
            body = self._load(method, params["playlistId"] + (f".{token}" if token else ""))
            if body is ...:
                return 404, {"error": {"errors": [{"reason": "playlistNotFound"}]}}
            return self._answer(body)
        if method == "videos":
            items = []
            for video_id in params["id"].split(","):
                body = self._load(method, video_id)
                if isinstance(body, dict) and "__status" in body:
                    return self._answer(body)
                if body is not ... and body is not None:
                    items.append(body)
            return 200, {"items": items}
        raise ValueError(method)


def _reason(body: dict[str, Any]) -> str:
    errors = (body.get("error") or {}).get("errors") or [{}]
    return str(errors[0].get("reason") or "")


class YouTubeClient:
    def __init__(self, transport: Transport) -> None:
        self.transport = transport
        self.units = 0

    def _get(self, method: str, params: dict[str, str]) -> dict[str, Any]:
        status, body = self.transport.get(method, params)
        self.units += 1  # every call here costs 1 unit, errors included (R3)
        if status == 200:
            return body
        reason = _reason(body)
        if reason in QUOTA_REASONS:
            raise YouTubeError("quota", "YouTube's daily allowance is used up.")
        if reason in UNREADABLE_REASONS or status == 404:
            raise YouTubeError(
                "unreadable", "This playlist can't be read. Make it public or unlisted."
            )
        if reason in KEY_REASONS or status in (400, 401, 403):
            raise YouTubeError(
                "key_rejected", f"YouTube rejected the API key ({reason or status})."
            )
        raise YouTubeError("outage", f"YouTube answered {status} ({reason}).")

    def playlist(self, playlist_id: str) -> dict[str, Any]:
        """The playlist resource; `unreadable` when YouTube doesn't show it to this key."""
        body = self._get("playlists", {"part": "snippet,status", "id": playlist_id})
        items = body.get("items") or []
        if not items or (items[0].get("status") or {}).get("privacyStatus") == "private":
            raise YouTubeError(
                "unreadable", "This playlist can't be read. Make it public or unlisted."
            )
        return items[0]

    def playlist_items(self, playlist_id: str) -> list[str]:
        """Video ids in playlist order (every page)."""
        return list(self._iter_items(playlist_id))

    def _iter_items(self, playlist_id: str) -> Iterator[str]:
        token = ""
        while True:
            params = {
                "part": "snippet,contentDetails,status",
                "playlistId": playlist_id,
                "maxResults": str(PAGE),
            }
            if token:
                params["pageToken"] = token
            body = self._get("playlistItems", params)
            for item in body.get("items") or []:
                video_id = (item.get("contentDetails") or {}).get("videoId")
                if video_id:
                    yield str(video_id)
            token = str(body.get("nextPageToken") or "")
            if not token:
                return

    def videos(self, ids: list[str]) -> dict[str, dict[str, Any]]:
        """id → video resource for the ids YouTube returns (missing = deleted or private)."""
        found: dict[str, dict[str, Any]] = {}
        unique = list(dict.fromkeys(ids))
        for start in range(0, len(unique), PAGE):
            chunk = unique[start : start + PAGE]
            body = self._get(
                "videos",
                {
                    "part": "snippet,contentDetails,status,localizations",
                    "id": ",".join(chunk),
                    "maxResults": str(PAGE),
                },
            )
            for item in body.get("items") or []:
                found[str(item.get("id"))] = item
        return found


def configured() -> bool:
    return bool(settings.YOUTUBE_FIXTURES or settings.YOUTUBE_API_KEY)


def get_client(variant: str = "") -> YouTubeClient:
    if settings.YOUTUBE_FIXTURES:
        return YouTubeClient(FixtureTransport(variant))
    if not settings.YOUTUBE_API_KEY:
        raise YouTubeError("no_key", "No YouTube key set (YOUTUBE_API_KEY).")
    return YouTubeClient(LiveTransport(settings.YOUTUBE_API_KEY))
