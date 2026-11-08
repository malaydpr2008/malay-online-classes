"""One playlist sync: read everything from YouTube first, then apply in one transaction (R8, R9)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from cms import revalidate
from courses import totals
from courses.models import ChapterPage, LessonPage

from . import problems, writer
from .client import YouTubeClient, YouTubeError, get_client
from .models import (
    ItemState,
    Outcome,
    PlaylistLink,
    ProblemKind,
    SyncedItem,
    SyncRun,
    Trigger,
)
from .parse import VideoState, video_state

logger = logging.getLogger(__name__)
LOCK_SECONDS = 600
PACIFIC = ZoneInfo("America/Los_Angeles")  # YouTube resets its quota at midnight Pacific (R3)
OUTAGE_RUNS = 3
LINK_PROBLEMS = {ProblemKind.PLAYLIST_UNREADABLE, ProblemKind.YOUTUBE_OUTAGE}


@dataclass
class Fetched:
    title: str
    order: list[str]
    states: dict[str, VideoState]


@dataclass
class Summary:
    new: int = 0
    updated: int = 0
    unavailable: int = 0
    left: int = 0
    moved: int = 0
    hindi: int = 0
    live_changed: bool = False
    chapters: set[int] = field(default_factory=set)

    def as_dict(self) -> dict[str, int]:
        return {"new": self.new, "updated": self.updated, "unavailable": self.unavailable,
                "left": self.left, "moved": self.moved, "hindi": self.hindi}  # fmt: skip


def units_today(now: datetime | None = None) -> int:
    now = now or timezone.now()
    midnight = datetime.combine(now.astimezone(PACIFIC).date(), time.min, tzinfo=PACIFIC)
    total = SyncRun.objects.filter(started_at__gte=midnight).aggregate(total=Sum("units"))["total"]
    return int(total or 0)


def fetch(client: YouTubeClient, link: PlaylistLink) -> Fetched:
    playlist = client.playlist(link.playlist_id)
    order = list(dict.fromkeys(client.playlist_items(link.playlist_id)))
    found = client.videos(order) if order else {}
    states = {video_id: video_state(video_id, found.get(video_id)) for video_id in order}
    return Fetched(str((playlist.get("snippet") or {}).get("title") or ""), order, states)


def snapshot(state: VideoState, position: int) -> dict[str, Any]:
    return {"title": state.title, "description": state.description, "thumbnail": state.thumbnail,
            "duration": state.duration, "available": state.available, "reason": state.reason,
            "position": position}  # fmt: skip


def _owned_lessons() -> set[int]:
    return set(
        SyncedItem.objects.filter(
            state__in=[ItemState.PRESENT, ItemState.LEFT], lesson__isnull=False
        ).values_list("lesson_id", flat=True)
    )


def _attach(item: SyncedItem, lesson: LessonPage) -> None:
    item.lesson = lesson
    item.lesson_key = lesson.translation_key


def _new_item(link: PlaylistLink, state: VideoState, position: int, summary: Summary) -> None:
    course = link.target_course
    owned = _owned_lessons()
    video = writer.video_for(state)
    item = SyncedItem(link=link, youtube_id=state.youtube_id, position=position, video=video)
    lesson = writer.adoptable_lesson(course, state.youtube_id, owned)
    if lesson is not None:
        if writer.update_lesson(lesson, writer.lesson_fields(state)):
            summary.live_changed = True
        summary.updated += 1
    else:
        chapter = link.chapter or writer.landing_chapter(course, link.landing_chapter)
        lesson = writer.create_lesson(chapter, state, video)
        summary.new += 1
    _attach(item, lesson)
    writer.update_video(video, state, {})
    item.snapshot = snapshot(state, position)
    item.last_seen_at = timezone.now()
    item.save()


def _existing_item(item: SyncedItem, state: VideoState, position: int, summary: Summary) -> None:
    old = item.snapshot or {}
    if item.state == ItemState.LEFT:
        item.state = ItemState.PRESENT
        problems.clear([ProblemKind.LEFT_PLAYLIST], link=item.link, item=item)
        summary.live_changed = True
    if not state.available:
        if writer.update_video(item.video, state, old):
            summary.unavailable += 1
        problems.open_problem(
            ProblemKind.UNAVAILABLE, link=item.link, item=item, detail=state.reason
        )
    else:
        problems.clear([ProblemKind.UNAVAILABLE], link=item.link, item=item)
        changed_video = writer.update_video(item.video, state, old)
        if item.lesson_id is None:  # "Bring back" (FR-013)
            chapter = item.link.chapter or writer.landing_chapter(
                item.link.target_course, item.link.landing_chapter
            )
            _attach(item, writer.create_lesson(chapter, state, item.video))
            summary.new += 1
        elif (old.get("title"), old.get("description")) != (state.title, state.description):
            assert item.lesson is not None  # noqa: S101 - lesson_id checked above
            if writer.update_lesson(item.lesson, writer.lesson_fields(state)):
                summary.live_changed = True
            summary.updated += 1
        elif changed_video:
            summary.updated += 1
    item.position = position
    item.snapshot = (
        snapshot(state, position)
        if state.available
        else {**old, "available": False, "reason": state.reason}
    )
    item.last_seen_at = timezone.now()
    item.save()


def apply(link: PlaylistLink, fetched: Fetched) -> Summary:
    summary = Summary()
    items = {item.youtube_id: item for item in link.items.select_related("video", "lesson")}
    for position, video_id in enumerate(fetched.order):
        state = fetched.states[video_id]
        item = items.get(video_id)
        if item is None:
            if state.available and not state.upcoming:
                _new_item(link, state, position, summary)
            continue
        if item.state in (ItemState.KEPT, ItemState.DELETED_ON_SITE):
            item.position = position
            item.save(update_fields=["position"])
            continue
        if state.upcoming and item.lesson_id is None:
            continue
        _existing_item(item, state, position, summary)
    present = set(fetched.order)
    for video_id, item in items.items():
        if video_id not in present and item.state == ItemState.PRESENT:
            item.state = ItemState.LEFT
            item.save(update_fields=["state"])
            problems.open_problem(ProblemKind.LEFT_PLAYLIST, link=link, item=item)
            summary.left += 1
            summary.live_changed = True
    summary.moved = _reorder(link)
    if fetched.title and link.title != fetched.title:
        link.title = fetched.title[:200]
    from .hindi import prefill

    summary.hindi = prefill(link, fetched)
    _note_hindi(link, fetched)
    if summary.live_changed:
        totals.recompute(link.target_course)
        revalidate.schedule()
    return summary


HINDI_NOTE = "YouTube returned no translations (none added on YouTube, or the key can't read them)"


def _note_hindi(link: PlaylistLink, fetched: Fetched) -> None:
    """US5 scenario 4: recorded once as a silent problem, cleared when translations come back."""
    if not fetched.states:
        return
    if any(state.has_localizations for state in fetched.states.values()):
        problems.clear([ProblemKind.HINDI_UNREADABLE], link=link)
    else:
        problems.open_problem(ProblemKind.HINDI_UNREADABLE, link=link, detail=HINDI_NOTE)


def _reorder(link: PlaylistLink) -> int:
    rows = (
        link.items.filter(state=ItemState.PRESENT, lesson__isnull=False)
        .order_by("position")
        .values_list("lesson_id", flat=True)
    )
    order = list(rows)
    if not order:
        return 0
    chapters = ChapterPage.objects.filter(
        pk__in=[
            lesson.get_parent().pk
            for lesson in LessonPage.objects.filter(pk__in=order).only("path", "depth")
        ]
    )
    return sum(writer.reorder(chapter, order) for chapter in chapters)


def _record_error(link: PlaylistLink, run: SyncRun, error: YouTubeError) -> None:
    run.outcome = Outcome.ERROR
    run.error = error.message
    link.last_outcome = Outcome.ERROR
    link.last_error = error.message
    if error.kind == "key_rejected":
        problems.open_problem(ProblemKind.KEY_REJECTED, detail=error.message)
    elif error.kind == "quota":
        problems.open_problem(ProblemKind.CEILING_REACHED, detail=error.message)
    elif error.kind == "unreadable":
        problems.open_problem(ProblemKind.PLAYLIST_UNREADABLE, link=link, detail=error.message)
    elif error.kind == "outage":
        recent = list(
            link.runs.exclude(pk=run.pk).values_list("outcome", flat=True)[: OUTAGE_RUNS - 1]
        )
        if len(recent) == OUTAGE_RUNS - 1 and all(o == Outcome.ERROR for o in recent):
            problems.open_problem(ProblemKind.YOUTUBE_OUTAGE, link=link, detail=error.message)


def ceiling_reached() -> bool:
    return units_today() >= settings.YOUTUBE_DAILY_UNIT_CEILING


def run(
    link: PlaylistLink,
    *,
    trigger: str = Trigger.DAILY,
    user: Any = None,
    variant: str = "",
    client: YouTubeClient | None = None,
) -> SyncRun:
    """Sync one playlist. Never raises for YouTube problems: they're recorded on the run."""
    run_row = SyncRun(link=link, trigger=trigger, triggered_by=user)
    if ceiling_reached():
        run_row.outcome = Outcome.SKIPPED
        run_row.error = "Daily YouTube limit reached; syncing resumes tomorrow."
        run_row.finished_at = timezone.now()
        run_row.save()
        problems.open_problem(ProblemKind.CEILING_REACHED, detail=run_row.error)
        return run_row
    lock = f"ytsync:lock:{link.pk}"
    if not cache.add(lock, 1, LOCK_SECONDS):
        run_row.outcome = Outcome.SKIPPED
        run_row.error = "Another sync of this playlist is running."
        run_row.finished_at = timezone.now()
        run_row.save()
        return run_row
    run_row.save()
    try:
        client = client or get_client(variant)
        try:
            fetched = fetch(client, link)
            with transaction.atomic():
                summary = apply(link, fetched)
                link.last_outcome = Outcome.OK
                link.last_error = ""
                link.last_summary = summary.as_dict()
                run_row.summary = summary.as_dict()
                problems.clear(LINK_PROBLEMS, link=link)
                problems.clear([ProblemKind.KEY_REJECTED])
        except YouTubeError as error:
            _record_error(link, run_row, error)
        except Exception as error:
            logger.exception("ytsync: playlist %s failed", link.playlist_id)
            run_row.outcome = Outcome.ERROR
            run_row.error = link.last_error = f"Sync failed: {error}"[:500]
            link.last_outcome = Outcome.ERROR
    except YouTubeError as error:  # no key
        run_row.outcome = Outcome.ERROR
        run_row.error = link.last_error = error.message
        link.last_outcome = Outcome.ERROR
    finally:
        cache.delete(lock)
        run_row.units = client.units if client is not None else 0
        run_row.finished_at = timezone.now()
        run_row.save()
        link.last_synced_at = run_row.finished_at
        if trigger == Trigger.MANUAL:
            link.last_manual_at = run_row.finished_at
        link.save()
    return run_row
