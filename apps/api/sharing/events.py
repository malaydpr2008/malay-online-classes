"""Recording a share (slice 008 US4, FR-013 to FR-015). The content must be public; the campaign
is derived here from its path, never taken from the client."""

from __future__ import annotations

from uuid import UUID

from courses.paths import learning_path_path
from courses.public import public_paths
from engagement import targets

from .models import ShareEvent


def content_path(kind: str, key: UUID) -> str | None:
    """The locale-less path of public content, or None when it isn't public."""
    if kind == ShareEvent.Kind.PATH:
        path = public_paths().filter(translation_key=key).first()
        return learning_path_path(path) if path else None
    target = targets.resolve(kind, key)
    if target and kind == ShareEvent.Kind.ARTICLE:
        return f"/blog/{target.page.slug}"  # locale-less, also for a Hindi-only article
    return target.path if target else None


def record(kind: str, key: UUID, channel: str, language: str) -> ShareEvent | None:
    path = content_path(kind, key)
    if path is None:
        return None
    campaign = path.strip("/") or "home"
    return ShareEvent.objects.create(
        kind=kind, key=key, channel=channel, language=language, campaign=campaign
    )
