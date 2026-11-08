"""The rules for linking, syncing and taking lessons back (US1, US3, US6; contracts/site-api.md)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone
from wagtail.log_actions import log

from cms import revalidate
from courses import totals
from courses.models import ChapterPage, CoursePage, Format

from . import problems
from .client import YouTubeError, configured, get_client
from .models import ItemState, PlaylistLink, ProblemKind, SyncedItem, SyncRun, Trigger
from .parse import playlist_id

MANUAL_INTERVAL = timedelta(seconds=60)


class SyncRuleError(ValueError):
    """A request the rules refuse; the message is shown to the editor as is."""


def _course_of(chapter: ChapterPage) -> CoursePage:
    return chapter.get_parent().specific


def _check_target(course: CoursePage | None, chapter: ChapterPage | None) -> CoursePage:
    if (course is None) == (chapter is None):
        raise SyncRuleError("Choose a course or one of its chapters.")
    target_course = course or _course_of(chapter)  # type: ignore[arg-type]
    if not isinstance(target_course, CoursePage) or target_course.format != Format.SERIES:
        raise SyncRuleError("Only series courses can be linked to a playlist.")
    if target_course.locale.language_code != "en":
        raise SyncRuleError("Link the English course; Hindi follows by translation.")
    chapter_ids = list(ChapterPage.objects.child_of(target_course).values_list("pk", flat=True))
    links = PlaylistLink.objects.filter(course=target_course) | PlaylistLink.objects.filter(
        chapter_id__in=chapter_ids
    )
    if course is not None and links.exists():
        raise SyncRuleError("This course already has playlists linked; unlink them first.")
    if chapter is not None and links.filter(course__isnull=False).exists():
        raise SyncRuleError("The whole course is linked to a playlist already.")
    if chapter is not None and links.filter(chapter=chapter).exists():
        raise SyncRuleError("This chapter is linked to a playlist already.")
    return target_course


def where(link: PlaylistLink) -> str:
    if link.course is not None:
        return f'the course "{link.course.title}"'
    chapter = link.chapter
    title = chapter.title if chapter is not None else "?"
    return f'the chapter "{title}" of "{link.target_course.title}"'


def link(
    *,
    user: Any,
    url: str,
    course: CoursePage | None = None,
    chapter: ChapterPage | None = None,
    landing_chapter: ChapterPage | None = None,
    variant: str = "",
) -> PlaylistLink:
    """Check the playlist is readable (1 unit), save the link, start the first sync (FR-001-003)."""
    if not configured():
        raise SyncRuleError("No YouTube key set (YOUTUBE_API_KEY), so playlists can't be linked.")
    pid = playlist_id(url)
    if pid is None:
        raise SyncRuleError("Enter a YouTube playlist link (youtube.com/playlist?list=…).")
    existing = PlaylistLink.objects.filter(playlist_id=pid).first()
    if existing is not None:
        raise SyncRuleError(f"This playlist is already linked to {where(existing)}.")
    target_course = _check_target(course, chapter)
    if landing_chapter is not None and (
        course is None or landing_chapter.get_parent().pk != target_course.pk
    ):
        raise SyncRuleError("The landing chapter must be a chapter of the linked course.")
    client = get_client(variant)
    check = SyncRun(trigger=Trigger.LINK, triggered_by=user)
    try:
        playlist = client.playlist(pid)
    except YouTubeError as error:
        check.units, check.outcome, check.error = client.units, "error", error.message
        check.finished_at = timezone.now()
        check.save()
        raise SyncRuleError(error.message) from error
    with transaction.atomic():
        created = PlaylistLink.objects.create(
            playlist_id=pid,
            title=str((playlist.get("snippet") or {}).get("title") or "")[:200],
            course=course,
            chapter=chapter,
            landing_chapter=landing_chapter,
            linked_by=user,
        )
        check.link = created
        check.units = client.units
        check.finished_at = timezone.now()
        check.save()
        log(instance=target_course, action="ytsync.link", user=user,
            data={"playlist": pid, "link": created.pk})  # fmt: skip
    from .tasks import sync_playlist

    user_id = getattr(user, "pk", None)
    transaction.on_commit(lambda: sync_playlist.delay(created.pk, Trigger.MANUAL, user_id, variant))
    return created


def sync_now(link_obj: PlaylistLink, *, user: Any, variant: str = "") -> None:
    """At most once a minute per playlist (FR-017)."""
    if not configured():
        raise SyncRuleError("No YouTube key set (YOUTUBE_API_KEY).")
    last = link_obj.last_manual_at
    if last and timezone.now() - last < MANUAL_INTERVAL:
        raise SyncRuleError("This playlist was synced less than a minute ago. Try again shortly.")
    PlaylistLink.objects.filter(pk=link_obj.pk).update(last_manual_at=timezone.now())
    from .tasks import sync_playlist

    user_id = getattr(user, "pk", None)
    transaction.on_commit(
        lambda: sync_playlist.delay(link_obj.pk, Trigger.MANUAL, user_id, variant)
    )


def _republish_course(item: SyncedItem) -> None:
    totals.recompute(item.link.target_course)
    revalidate.schedule()


@transaction.atomic
def unlink(link_obj: PlaylistLink, *, user: Any) -> int:
    """Lessons stay as ordinary lessons the website owns (US6). Returns how many lessons stay."""
    course = link_obj.target_course
    hidden = link_obj.items.filter(state=ItemState.LEFT).exists()
    kept = link_obj.items.exclude(lesson=None).count()
    log(instance=course, action="ytsync.unlink", user=user,
        data={"playlist": link_obj.playlist_id})  # fmt: skip
    link_obj.delete()  # items and problems go with it (CASCADE)
    if hidden:
        totals.recompute(course)
        revalidate.schedule()
    return kept


@transaction.atomic
def keep(item: SyncedItem, *, user: Any) -> None:
    """Left the playlist → kept on the website, detached from sync (US3 scenario 5)."""
    item = SyncedItem.objects.select_for_update().get(pk=item.pk)
    if item.state != ItemState.LEFT:
        raise SyncRuleError("Only a lesson whose video left the playlist can be kept.")
    item.state = ItemState.KEPT
    item.save(update_fields=["state"])
    problems.clear([ProblemKind.LEFT_PLAYLIST, ProblemKind.UNAVAILABLE], link=item.link, item=item)
    if item.lesson is not None:
        log(
            instance=item.lesson,
            action="ytsync.keep",
            user=user,
            data={"youtube_id": item.youtube_id},
        )
    _republish_course(item)


@transaction.atomic
def bring_back(item: SyncedItem, *, user: Any) -> None:
    """A lesson deleted on the website is recreated as a draft at the next sync (FR-013)."""
    item = SyncedItem.objects.select_for_update().get(pk=item.pk)
    if item.state != ItemState.DELETED_ON_SITE:
        raise SyncRuleError("Only a lesson deleted on the website can be brought back.")
    item.state = ItemState.PRESENT
    item.lesson = None
    item.lesson_key = None
    item.snapshot = {}
    item.save(update_fields=["state", "lesson", "lesson_key", "snapshot"])
    log(instance=item.video, action="ytsync.bring_back", user=user,
        data={"youtube_id": item.youtube_id})  # fmt: skip


def is_synced(lesson_id: int | None) -> SyncedItem | None:
    """The sync item that owns a lesson (present or left), if any."""
    if lesson_id is None:
        return None
    return (
        SyncedItem.objects.filter(
            lesson_id=lesson_id, state__in=[ItemState.PRESENT, ItemState.LEFT]
        )
        .select_related("link")
        .first()
    )


def video_is_synced(video_id: int | None) -> bool:
    return (
        bool(video_id)
        and SyncedItem.objects.filter(video_id=video_id, state=ItemState.PRESENT).exists()
    )
