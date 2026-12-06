"""Whether this request renders an admin preview (slice 018a, research R3).

Saved-block placements show published versions to readers, and latest revisions inside previews:
the preview views wrap their serialisation in `previewing()`.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_previewing: ContextVar[bool] = ContextVar("cms_previewing", default=False)


def preview_active() -> bool:
    return _previewing.get()


@contextmanager
def previewing() -> Iterator[None]:
    token = _previewing.set(True)
    try:
        yield
    finally:
        _previewing.reset(token)
