"""Sync writes to lessons and videos: create/adopt (R10), live/draft fields (R6), order (R7)."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.utils.text import slugify
from wagtail.log_actions import log
from wagtail.models import Page

from courses.models import ChapterPage, CoursePage, LessonKind, LessonPage, lesson_slug_error
from videos.models import Provider, Status, VideoAsset

from .parse import VideoState

TITLE_MAX = 255
SLUG_MAX = 60
NEW_CHAPTER_TITLE = "New videos"
NEW_CHAPTER_SLUG = "new-videos"
SOURCE = {"source": "youtube"}


def short_title(title: str, limit: int = TITLE_MAX) -> str:
    return title if len(title) <= limit else title[: limit - 1].rstrip() + "…"


def landing_chapter(course: CoursePage, preferred: ChapterPage | None) -> ChapterPage:
    """Where new videos of a course link go: the chosen chapter, the first, or a draft one."""
    if preferred is not None:
        return preferred
    first = ChapterPage.objects.child_of(course).order_by("path").first()
    if first is not None:
        return first
    chapter = ChapterPage(title=NEW_CHAPTER_TITLE, slug=NEW_CHAPTER_SLUG, live=False)
    course.add_child(instance=chapter)
    chapter.save_revision()
    return chapter


def unique_slug(title: str, youtube_id: str, chapter: ChapterPage) -> str:
    base = slugify(title)[:SLUG_MAX].strip("-")
    if not base or not base.isascii():
        base = slugify(f"video-{youtube_id}").replace("_", "-")
    slug, n = base, 2
    while lesson_slug_error(slug, chapter, None):
        slug = f"{base[: SLUG_MAX - 4]}-{n}"
        n += 1
    return slug


def video_for(state: VideoState) -> VideoAsset:
    """The library video for a YouTube id: reused when it exists, else a Ready YouTube asset."""
    video = VideoAsset.objects.filter(youtube_id=state.youtube_id).order_by("pk").first()
    if video is not None:
        return video
    video = VideoAsset.objects.create(
        title=short_title(state.title, 200) or state.youtube_id,
        provider=Provider.YOUTUBE,
        youtube_id=state.youtube_id,
        status=Status.READY,
        duration_seconds=state.duration,
    )
    log(instance=video, action="wagtail.create", user=None, data=SOURCE)
    if state.thumbnail:
        schedule_poster(video, state.thumbnail)
    return video


def schedule_poster(video: VideoAsset, url: str) -> None:
    from videos.tasks import fetch_youtube_poster

    transaction.on_commit(lambda: fetch_youtube_poster.delay(video.pk, url))


def update_video(video: VideoAsset, state: VideoState, old: dict[str, Any]) -> bool:
    """YouTube-owned video fields; returns True when something changed."""
    fields: list[str] = []
    title = short_title(state.title, 200)
    if title and video.title != title:
        video.title = title
        fields.append("title")
    if state.duration and video.duration_seconds != state.duration:
        video.duration_seconds = state.duration
        fields.append("duration_seconds")
    if video.youtube_available != state.available:
        video.youtube_available = state.available
        fields.append("youtube_available")
    if fields:
        video.save(update_fields=[*fields, "updated_at"])
        log(instance=video, action="ytsync.update", user=None, data={**SOURCE, "fields": fields})
    if state.thumbnail and state.thumbnail != old.get("thumbnail") and old:
        schedule_poster(video, state.thumbnail)
        return True
    return bool(fields)


def adoptable_lesson(course: Page, youtube_id: str, owned: set[int]) -> LessonPage | None:
    """A hand-made lesson of this course already using the video, not owned by another link."""
    candidates = (
        LessonPage.objects.descendant_of(course)
        .filter(locale_id=course.locale_id, kind=LessonKind.VIDEO, video__youtube_id=youtube_id)
        .exclude(pk__in=owned)
        .order_by("path")
    )
    return candidates.first()


def create_lesson(chapter: ChapterPage, state: VideoState, video: VideoAsset) -> LessonPage:
    """A draft video lesson (never published by the sync, FR-005)."""
    lesson = LessonPage(
        title=short_title(state.title) or state.youtube_id,
        slug=unique_slug(state.title, state.youtube_id, chapter),
        kind=LessonKind.VIDEO,
        video=video,
        about_video=state.description,
        live=False,
    )
    chapter.add_child(instance=lesson)
    lesson.save_revision(log_action=False)
    log(instance=lesson, action="ytsync.create", user=None, data=SOURCE)
    return lesson


def lesson_fields(state: VideoState) -> dict[str, Any]:
    return {"title": short_title(state.title), "about_video": state.description}


def update_lesson(lesson: LessonPage, fields: dict[str, Any]) -> bool:
    """Write YouTube-owned fields to the live page and the latest draft (R6).

    Returns True when the live website changed without a publish (the caller revalidates).
    """
    lesson = LessonPage.objects.get(pk=lesson.pk)
    draft = lesson.get_latest_revision_as_object()
    if all(getattr(draft, k) == v for k, v in fields.items()) and all(
        getattr(lesson, k) == v for k, v in fields.items()
    ):
        return False
    data = {**SOURCE, "fields": sorted(fields)}
    if lesson.live and not lesson.has_unpublished_changes:
        for name, value in fields.items():
            setattr(lesson, name, value)
        revision = lesson.save_revision(log_action=False, clean=False)
        revision.publish(log_action=False)  # fires the usual publish signals (totals, revalidate)
        log(instance=lesson, action="ytsync.update", user=None, data=data)
        return False
    live_changed = False
    if any(getattr(lesson, k) != v for k, v in fields.items()):
        update = dict(fields)
        if "title" in update:
            update["draft_title"] = update["title"]
        LessonPage.objects.filter(pk=lesson.pk).update(**update)  # the row a Visitor sees
        live_changed = lesson.live
    for name, value in fields.items():
        setattr(draft, name, value)
    draft.save_revision(log_action=False, clean=False)
    log(instance=lesson, action="ytsync.update", user=None, data=data)
    return live_changed


def reorder(chapter: ChapterPage, playlist_order: list[int]) -> int:
    """Synced lessons take the slots synced lessons hold now, in playlist order (R7).

    Lessons the sync doesn't own keep their exact positions. Returns the number of moves.
    """
    synced = set(playlist_order)
    current = list(
        LessonPage.objects.child_of(chapter).order_by("path").values_list("pk", flat=True)
    )
    in_chapter = [pk for pk in playlist_order if pk in current]
    slots = iter(in_chapter)
    target = [next(slots) if pk in synced else pk for pk in current]
    moves = 0
    for index, pk in enumerate(target):
        current = list(
            LessonPage.objects.child_of(chapter).order_by("path").values_list("pk", flat=True)
        )
        if current[index] == pk:
            continue
        page = Page.objects.get(pk=pk)
        if index == 0:
            page.move(Page.objects.get(pk=chapter.pk), "first-child")
        else:
            page.move(Page.objects.get(pk=target[index - 1]), "right")
        moves += 1
    return moves
