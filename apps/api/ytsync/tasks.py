"""Celery tasks: the daily sync, one playlist, problem emails, run pruning (R13, R14)."""

from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.utils import timezone, translation

from cms.paths import DEFAULT_LANGUAGE

from .client import configured
from .models import ADMIN_PROBLEMS, PlaylistLink, SyncProblem, SyncRun, Trigger

RUN_RETENTION_DAYS = 90


@shared_task(name="ytsync.sync_playlist")
def sync_playlist(
    link_id: int, trigger: str = Trigger.DAILY, user_id: int | None = None, variant: str = ""
) -> int | None:
    from .sync import run

    link = PlaylistLink.objects.filter(pk=link_id).first()
    if link is None:
        return None
    user = get_user_model().objects.filter(pk=user_id).first() if user_id else None
    return run(link, trigger=trigger, user=user, variant=variant).pk


@shared_task(name="ytsync.sync_all")
def sync_all() -> int:
    """Every linked playlist, one after another (no key and no fixtures: nothing runs)."""
    SyncRun.objects.filter(
        started_at__lt=timezone.now() - timedelta(days=RUN_RETENTION_DAYS)
    ).delete()
    if not configured():
        return 0
    ids = list(PlaylistLink.objects.order_by("pk").values_list("pk", flat=True))
    for link_id in ids:
        sync_playlist.delay(link_id, Trigger.DAILY)
    return len(ids)


def _admins() -> list:
    from accounts.roles import ADMIN, SUPER_ADMIN

    return list(
        get_user_model()
        .objects.filter(is_active=True, groups__name__in=[ADMIN, SUPER_ADMIN])
        .distinct()
    )


def recipients(problem: SyncProblem) -> list:
    if problem.kind in ADMIN_PROBLEMS or problem.link is None:
        return _admins()
    linker = problem.link.linked_by
    if linker is not None and linker.is_active and linker.is_staff:
        return [linker]
    return _admins()


def _context(problem: SyncProblem) -> dict:
    link = problem.link
    item = problem.item
    course = link.target_course if link else None
    lesson = item.lesson if item else None
    admin_path = f"/cms-admin/youtube-sync/{link.pk}/" if link else "/cms-admin/youtube-sync/"
    return {
        "kind": problem.kind,
        "course": course.title if course else "",
        "playlist": (link.title or link.playlist_id) if link else "",
        "lesson": lesson.title
        if lesson
        else (item.snapshot or {}).get("title", "")
        if item
        else "",
        "reason": problem.detail,
        "admin_url": settings.SITE_URL.rstrip("/") + admin_path,
    }


@shared_task(name="ytsync.notify_problem")
def notify_problem(problem_id: int) -> int:
    """Email a new problem once, in each recipient's language (FR-014)."""
    from accounts.tasks import send_email

    problem = SyncProblem.objects.filter(pk=problem_id, alerted_at=None, cleared_at=None).first()
    if problem is None:
        return 0
    context = _context(problem)
    sent = 0
    for user in recipients(problem):
        with translation.override(user.preferred_language or DEFAULT_LANGUAGE):
            subject = render_to_string("ytsync/email/problem_subject.txt", context)
            body = render_to_string("ytsync/email/problem_message.txt", context)
        send_email.delay(
            subject=" ".join(subject.split()),
            body=body,
            to=[user.email],
            from_email=settings.DEFAULT_FROM_EMAIL,
        )
        sent += 1
    SyncProblem.objects.filter(pk=problem.pk).update(alerted_at=timezone.now())
    return sent
