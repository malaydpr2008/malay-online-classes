"""Hindi prefill from YouTube's own translations, once per lesson (R11). Filled in by US5."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import PlaylistLink
    from .sync import Fetched


def prefill(link: PlaylistLink, fetched: Fetched) -> int:
    return 0
