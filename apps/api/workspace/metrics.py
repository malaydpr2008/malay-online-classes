"""The workspace's numbers (specs/015-admin-workspace/research.md R6).

Everything is derived from signed-in Learners' own records and counts public lessons of public
courses only (`courses.public`, through `learning.progress`). Visitors keep their progress on
their device, so the site has nothing to count for them. Results are cached for five minutes.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.models import Q

from core.languages import anchors
from courses.models import CoursePage, LessonPage
from learning.models import LessonProgress
from learning.progress import _public_lessons_of

from .periods import Period

CACHE_SECONDS = 300
CACHE_PREFIX = "workspace:v1"
MIN_LEARNERS = 5  # below this a rate or a drop-off lesson says nothing (FR-019)
TOP_COURSES = 5


@dataclass(frozen=True)
class Kpi:
    value: int
    previous: int | None  # None: no earlier period to compare with

    @property
    def change(self) -> str:
        """+25 %, -10 %, "new" (from nothing), "no change", or empty when there is nothing to say"""
        if self.previous is None or (self.previous == 0 and self.value == 0):
            return ""
        if self.previous == 0:
            return "new"
        percent = round((self.value - self.previous) * 100 / self.previous)
        if percent == 0:
            return "no change"
        return f"+{percent} %" if percent > 0 else f"-{abs(percent)} %"

    @property
    def direction(self) -> str:
        if self.previous is None or self.value == self.previous:
            return "flat"
        return "up" if self.value > self.previous else "down"


@dataclass(frozen=True)
class TopCourse:
    course_id: int
    title: str
    active: int
    completions: int


@dataclass(frozen=True)
class Kpis:
    new_learners: Kpi
    active_learners: Kpi
    completions: Kpi
    top_courses: list[TopCourse]
    as_of: datetime


@dataclass(frozen=True)
class LessonRow:
    lesson_id: int
    title: str
    position: int
    started: int
    completed: int
    is_drop_off: bool = False


@dataclass(frozen=True)
class CourseRow:
    course_id: int
    title: str
    lessons: int
    started: int
    completed: int
    rate: int | None  # whole percent; None below MIN_LEARNERS
    drop_off: str  # the lesson's title; "" when none is shown
    funnel: list[LessonRow] = field(default_factory=list)


# ── the public structure ───────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Structure:
    """Public lessons in reading order per course, and the reverse map."""

    lessons: dict[int, list[tuple[int, str]]]  # course id → [(lesson id, title)]
    titles: dict[int, str]  # course id → title
    course_of: dict[int, int]  # lesson id → course id


def structure(courses: list[CoursePage]) -> Structure:
    if not courses:
        return Structure({}, {}, {})
    by_key = _public_lessons_of(courses)
    # progress rows point at each lesson's anchor (slice 018d), so the ids here are anchors
    first = anchors(
        LessonPage, [lesson.translation_key for rows in by_key.values() for lesson in rows]
    )
    lessons = {
        course.pk: [
            (first[lesson.translation_key], lesson.title)
            for lesson in by_key.get(course.translation_key, [])
        ]
        for course in courses
    }
    course_of = {pk: course_id for course_id, rows in lessons.items() for pk, _ in rows}
    return Structure(lessons, {course.pk: course.title for course in courses}, course_of)


def _in(period: Period, column: str) -> Q:
    wanted = Q(**{f"{column}__lt": period.end})
    if period.start is not None:
        wanted &= Q(**{f"{column}__gte": period.start})
    return wanted


# ── KPIs ───────────────────────────────────────────────────────────────────────────────────


def _new_learners(period: Period) -> int:
    User = get_user_model()
    return User.objects.filter(_in(period, "date_joined"), is_staff=False).count()


def _activity(period: Period, lesson_ids: list[int]) -> tuple[int, int]:
    """(distinct active Learners, lesson completions) on public lessons in the period."""
    rows = LessonProgress.objects.filter(lesson_id__in=lesson_ids)
    active = rows.filter(_in(period, "last_touched_at")).values("user_id").distinct().count()
    completions = rows.filter(_in(period, "completed_at")).count()
    return active, completions


def _top_courses(period: Period, shape: Structure) -> list[TopCourse]:
    rows = (
        LessonProgress.objects.filter(lesson_id__in=list(shape.course_of))
        .filter(_in(period, "last_touched_at"))
        .values_list("lesson_id", "user_id", "completed_at")
    )
    active: dict[int, set[int]] = defaultdict(set)
    completions: dict[int, int] = defaultdict(int)
    for lesson_id, user_id, completed_at in rows.iterator(chunk_size=5000):
        course_id = shape.course_of[lesson_id]
        active[course_id].add(user_id)
        if completed_at is not None and (period.start is None or completed_at >= period.start):
            completions[course_id] += 1
    ranked = sorted(
        active,
        key=lambda pk: (-len(active[pk]), -completions[pk], shape.titles[pk].lower()),
    )
    return [
        TopCourse(pk, shape.titles[pk], len(active[pk]), completions[pk])
        for pk in ranked[:TOP_COURSES]
    ]


def kpis(period: Period, courses: list[CoursePage]) -> Kpis:
    """Site-wide numbers for the period, each against the period before it."""
    shape = structure(courses)
    lesson_ids = list(shape.course_of)
    previous = period.previous()
    active, completions = _activity(period, lesson_ids)
    before = _activity(previous, lesson_ids) if previous else (None, None)
    return Kpis(
        new_learners=Kpi(_new_learners(period), _new_learners(previous) if previous else None),
        active_learners=Kpi(active, before[0]),
        completions=Kpi(completions, before[1]),
        top_courses=_top_courses(period, shape),
        as_of=period.end,
    )


# ── course analytics ───────────────────────────────────────────────────────────────────────


def _drop_off(lesson_ids: list[int], opened: list[set[int]]) -> int | None:
    """Index of the lesson after which most Learners stopped (never the last; ties: the earlier).

    "Stopped after a lesson": opened it and never opened the next one.
    """
    best, most = None, 0
    for index in range(len(lesson_ids) - 1):
        here, following = lesson_ids[index], lesson_ids[index + 1]
        gone = sum(1 for seen in opened if here in seen and following not in seen)
        if gone > most:
            best, most = index, gone
    return best


def course_report(period: Period, courses: list[CoursePage]) -> list[CourseRow]:
    """One row per course: Learners who started (in the period), who completed, rate, drop-off.

    A Learner belongs to the period when their first record on the course was made in it; the
    funnel then follows that group through the course's public lessons.
    """
    shape = structure(courses)
    rows = LessonProgress.objects.filter(lesson_id__in=list(shape.course_of))

    # (user, course) → first touch and the lessons they opened / completed
    first: dict[tuple[int, int], datetime] = {}
    opened: dict[tuple[int, int], set[int]] = defaultdict(set)
    done: dict[tuple[int, int], set[int]] = defaultdict(set)
    grouped = rows.values_list("user_id", "lesson_id", "created_at", "completed_at")
    for user_id, lesson_id, created, finished in grouped.iterator(chunk_size=5000):
        key = (user_id, shape.course_of[lesson_id])
        opened[key].add(lesson_id)
        if finished:
            done[key].add(lesson_id)
        if key not in first or created < first[key]:
            first[key] = created

    cohort: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for key, created in first.items():
        if created < period.end and (period.start is None or created >= period.start):
            cohort[key[1]].append(key)

    report = []
    for course_id, lessons in shape.lessons.items():
        members = cohort.get(course_id, [])
        lesson_ids = [pk for pk, _ in lessons]
        completed = sum(1 for key in members if all(pk in done[key] for pk in lesson_ids))
        funnel = [
            LessonRow(
                lesson_id=pk,
                title=title,
                position=index + 1,
                started=sum(1 for key in members if pk in opened[key]),
                completed=sum(1 for key in members if pk in done[key]),
            )
            for index, (pk, title) in enumerate(lessons)
        ]
        started = len(members)
        enough = started >= MIN_LEARNERS
        at = _drop_off(lesson_ids, [opened[key] for key in members]) if enough else None
        if at is not None:
            funnel[at] = LessonRow(**{**funnel[at].__dict__, "is_drop_off": True})
        report.append(
            CourseRow(
                course_id=course_id,
                title=shape.titles[course_id],
                lessons=len(lessons),
                started=started,
                completed=completed,
                rate=completed * 100 // started if enough else None,
                drop_off=funnel[at].title if at is not None else "",
                funnel=funnel,
            )
        )
    return sorted(report, key=lambda row: (-row.started, row.title.lower()))


# ── cached entry points ────────────────────────────────────────────────────────────────────


def _cached(name: str, period: Period, scope: str, build: Any) -> Any:
    key = f"{CACHE_PREFIX}:{name}:{period.key}:{scope}"
    found = cache.get(key)
    if found is None:
        found = build()
        cache.set(key, found, CACHE_SECONDS)
    return found


def cached_kpis(period: Period, courses: list[CoursePage]) -> Kpis:
    return _cached("kpis", period, "all", lambda: kpis(period, courses))


def cached_course_report(period: Period, courses: list[CoursePage], scope: str) -> list[CourseRow]:
    return _cached("courses", period, scope, lambda: course_report(period, courses))
