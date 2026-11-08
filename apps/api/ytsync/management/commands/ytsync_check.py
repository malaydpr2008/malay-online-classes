"""Live check of one playlist with the real key (`just yt-check URL`; research C1-C3).

Prints what this key can see: whether the playlist is readable (unlisted?), how many videos and
their privacy, whether YouTube returned `localizations` (Hindi), and the units used. Writes
nothing and links nothing.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ytsync.client import YouTubeError, get_client
from ytsync.parse import playlist_id, video_state


class Command(BaseCommand):
    help = "Check what the YouTube key can read of a playlist (live; writes nothing)"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("url", help="Playlist link or id")

    def handle(self, *args: Any, **options: Any) -> None:
        if settings.YOUTUBE_FIXTURES:
            raise CommandError(
                "This is a live check: set YOUTUBE_API_KEY and YOUTUBE_FIXTURES=false"
            )
        pid = playlist_id(options["url"])
        if pid is None:
            raise CommandError("Not a YouTube playlist link")
        client = get_client()
        try:
            playlist = client.playlist(pid)
            ids = client.playlist_items(pid)
            found = client.videos(ids)
        except YouTubeError as error:
            self.stdout.write(f"{pid}: NOT readable with this key ({error.kind}: {error.message})")
            self.stdout.write(f"Units used: {client.units}")
            return
        states = [video_state(v, found.get(v)) for v in ids]
        privacy = Counter((found.get(v) or {}).get("status", {}).get("privacyStatus", "missing")
                          for v in ids)  # fmt: skip
        self.stdout.write(f"Playlist: {playlist['snippet']['title']} "
                          f"({playlist.get('status', {}).get('privacyStatus')})")  # fmt: skip
        self.stdout.write(f"Videos: {len(ids)}; privacy: {dict(privacy)}")
        self.stdout.write(f"Unavailable: {sum(not s.available for s in states)}; "
                          f"upcoming: {sum(s.upcoming for s in states)}")  # fmt: skip
        self.stdout.write(f"localizations returned: {sum(s.has_localizations for s in states)}; "
                          f"with Hindi: {sum(bool(s.hi_title) for s in states)}")  # fmt: skip
        self.stdout.write(f"Units used: {client.units}")
