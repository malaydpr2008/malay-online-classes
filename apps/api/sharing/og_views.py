"""GET /og/{kind}/{key}/{locale}-{version}.jpg (slice 008, contracts/sharing-api.md, research R2).

Caddy serves a card straight from MEDIA_ROOT/og/ once it exists; only misses reach this view, which
renders the current card once, writes it there and deletes older versions of the same card.
"""

from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse, HttpResponsePermanentRedirect
from django.views.decorators.http import require_safe

from .cards import Card, resolve_card
from .render import render

IMMUTABLE = "public, max-age=31536000, immutable"


def card_file(card: Card) -> Path:
    return Path(settings.MEDIA_ROOT) / card.relative_file


def ensure_rendered(card: Card) -> bytes:
    """The card's JPEG, rendered and written on first use; older versions are removed."""
    target = card_file(card)
    if target.exists():
        return target.read_bytes()
    data = render(card)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".tmp")
    temporary.write_bytes(data)
    temporary.replace(target)  # atomic: Caddy never serves a half-written file
    for old in target.parent.glob(f"{card.locale}-*.jpg"):
        if old != target:
            old.unlink(missing_ok=True)
    return data


@require_safe
def card_image(
    request: HttpRequest, kind: str, key: str, locale: str, version: str
) -> HttpResponse:
    card = resolve_card(kind, key, locale)
    if card is None:
        raise Http404
    if version != card.version:
        return HttpResponsePermanentRedirect(card.url)
    response = HttpResponse(ensure_rendered(card), content_type="image/jpeg")
    response["Cache-Control"] = IMMUTABLE
    return response
