"""Open and clear sync problems; each one is emailed once (R13)."""

from __future__ import annotations

from collections.abc import Iterable

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import SILENT_PROBLEMS, PlaylistLink, ProblemKind, SyncedItem, SyncProblem


def open_problem(
    kind: str,
    *,
    link: PlaylistLink | None = None,
    item: SyncedItem | None = None,
    detail: str = "",
) -> SyncProblem | None:
    """Open a problem unless the same one is open already; returns it only when new."""
    existing = SyncProblem.objects.filter(link=link, item=item, kind=kind, cleared_at=None)
    if existing.exists():
        return None
    try:
        with transaction.atomic():
            problem = SyncProblem.objects.create(
                link=link, item=item, kind=kind, detail=detail[:200]
            )
    except IntegrityError:
        return None
    if kind not in SILENT_PROBLEMS:
        from .tasks import notify_problem

        transaction.on_commit(lambda: notify_problem.delay(problem.pk))
    return problem


def clear(
    kinds: Iterable[str],
    *,
    link: PlaylistLink | None = None,
    item: SyncedItem | None = None,
    any_item: bool = False,
) -> int:
    """Close open problems silently (FR-014: fixed problems clear themselves)."""
    problems = SyncProblem.objects.filter(kind__in=kinds, cleared_at=None, link=link)
    if not any_item:
        problems = problems.filter(item=item)
    return problems.update(cleared_at=timezone.now())


def open_for(link: PlaylistLink) -> list[SyncProblem]:
    return list(
        SyncProblem.objects.filter(link=link, cleared_at=None)
        .select_related("item")
        .order_by("opened_at")
    )


def global_open() -> list[SyncProblem]:
    return list(
        SyncProblem.objects.filter(
            link=None,
            cleared_at=None,
            kind__in=[ProblemKind.KEY_REJECTED, ProblemKind.CEILING_REACHED],
        )
    )
