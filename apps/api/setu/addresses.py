"""Web addresses of the institute service (slice 026c, contracts/addresses.md).

The service carries the Shreeji Tutorials name and lives under `/institute/…` (ADR-0020); this is
the only place the API writes one of its addresses. Paths only: `telegram.texts.site_url` adds
the host and the language. `apps/web/src/lib/setu-paths.ts` mirrors it; both test the same pairs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Institute

ROOT = "/institute"

# Names directly under /institute/ that only the service may use (FR-011). `gallery` belongs to the
# brand gallery
# page; `events`, `news`, `centres` are kept for later slices.
RESERVED = frozenset(
    {
        "gallery", "work", "apply", "invite", "join", "my", "for-institutes", "register",
        "events", "news", "centres",
    }
)  # fmt: skip


def work(slug: str = "", part: str = "") -> str:
    """`/institute/work` (my institutes), `/institute/work/{slug}` and its parts."""
    path = f"{ROOT}/work"
    if slug:
        path += f"/{slug}"
    if part:
        path += f"/{part.strip('/')}"
    return path


def public(institute: Institute) -> str:
    """An institute's public page; the brand page itself for the brand's own centre (FR-018)."""
    if institute.brand_centre:
        return ROOT
    return f"{ROOT}/{institute.slug}"


def register() -> str:
    """The centre's registration form."""
    return f"{ROOT}/register"


def join(code: str = "") -> str:
    return f"{ROOT}/join/{code}" if code else f"{ROOT}/join"


def invite(token: str) -> str:
    return f"{ROOT}/invite/{token}"


def apply(slug: str = "") -> str:
    return f"{ROOT}/apply/{slug}" if slug else f"{ROOT}/apply"


def my(registration_id: int) -> str:
    return f"{ROOT}/my/{registration_id}"


def for_institutes() -> str:
    return f"{ROOT}/for-institutes"


def name_taken(slug: str) -> bool:
    """A reserved word or an institute's slug: refused for a page under the Shreeji Tutorials page
    (FR-011)."""
    from .models import Institute

    slug = slug.lower()
    return slug in RESERVED or Institute.objects.filter(slug=slug).exists()
