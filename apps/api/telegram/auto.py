"""Posts the bot writes by itself about what is new on the website (slice 023).

Once a minute `notice` asks the public rules of `courses`, `blog` and `qa` what visitors see now
and wasn't noticed yet, and makes a post of it (research R1 to R3). From there it is a post like
any other: `posts.py` sends it, `delivery.py` adds the share card in each chat's language.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from html import escape
from typing import Any
from uuid import UUID

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from django.utils.text import Truncator
from wagtail.models import Page

from blog.public import public_articles
from core import languages
from courses.models import CoursePage, Format, LessonPage
from courses.paths import course_path
from courses.public import course_candidates, public_lessons_by_key
from qa.public import question_candidates, question_path
from sharing import cards
from sharing.og_views import card_file
from sharing.render import render
from workspace.periods import KOLKATA

from . import access, posts, texts
from .models import AutoRule, Noticed, Post, PostButton, Source

logger = logging.getLogger(__name__)
Mode, Status = AutoRule.Mode, Post.Status
FRESH = timedelta(days=7)  # what was published longer ago isn't news
CALM = timedelta(minutes=10)  # "Send it by itself" leaves this time to stop it
EVENING = 19  # the hour, in India, when the day's lessons go by themselves
TITLES = 10  # of new lessons in one post
SIGNS = {Source.ARTICLE: "📝", Source.QUESTION: "❓"}  # before a title that says enough itself
PUBLIC: dict[str, Callable[[], QuerySet[Any]]] = {
    Source.COURSE: course_candidates,
    Source.ARTICLE: public_articles,
    Source.QUESTION: question_candidates,
}


def rules() -> list[AutoRule]:
    """One for each kind, in the order they are looked at: a course before its lessons."""
    return [AutoRule.objects.get_or_create(kind=kind)[0] for kind in Source.values]


# ── What a post says ─────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Side:
    """The post in one language."""

    body: str
    label: str
    url: str


def versions(source: str, key: UUID | None) -> dict[str, Any]:
    """Language → the public page in it, English first; empty when visitors can't see it."""
    kind = Source.COURSE if source == Source.LESSONS else source
    found = list(PUBLIC[kind]().filter(translation_key=key))
    if found and kind == Source.COURSE:
        # a course is public in every language it is written in, wherever its lessons are
        found = languages.versions(CoursePage, key)
    found.sort(key=lambda page: languages.shown_language(page) != languages.DEFAULT_LANGUAGE)
    return {languages.shown_language(page): page for page in found}


def _path(source: str, page: Any) -> str:
    if source == Source.ARTICLE:
        return f"/blog/{page.slug}"
    return question_path(page) if source == Source.QUESTION else course_path(page)


def _html(heading: str, text: str = "") -> str:
    below = f"<p>{escape(text, quote=False)}</p>" if text else ""
    return f"<p><b>{escape(heading, quote=False)}</b></p>{below}"


def _lessons_html(course: Any, lessons: list[LessonPage], language: str) -> str:
    key = "auto_lesson" if len(lessons) == 1 else "auto_lessons"
    title = Truncator(course.title).chars(120)
    heading = texts.text(key, language, title=title, number=str(len(lessons)))
    served = languages.serve(lessons, language)
    names = [Truncator(served[row.translation_key][0].title).chars(60) for row in lessons[:TITLES]]
    items = "".join(f"<li>{escape(name, quote=False)}</li>" for name in names)
    more = len(lessons) - len(names)
    rest = f"<p>{texts.text('auto_more', language, number=str(more))}</p>" if more else ""
    return f"{_html(heading)}<ul>{items}</ul>{rest}"


def _side(source: str, page: Any, lessons: list[LessonPage], language: str) -> Side:
    masterclass = source == Source.COURSE and page.format == Format.MASTERCLASS
    name = "masterclass" if masterclass else source
    if source == Source.LESSONS:
        body = _lessons_html(page, lessons, language)
    elif source == Source.COURSE:
        heading = texts.text(f"auto_{name}", language, title=page.title)
        body = _html(heading, page.short_description)
    else:
        is_article = source == Source.ARTICLE
        below = page.dek if is_article else texts.text("auto_answer", language)
        body = _html(f"{SIGNS[Source(source)]} {page.title}", below)
    return Side(
        body=body,
        label=texts.button(f"auto_{name}", language),
        url=texts.site_url(_path(source, page), language),
    )


def _lessons_of(post: Post) -> list[LessonPage]:
    if post.source != Source.LESSONS:
        return []
    found = public_lessons_by_key(post.noticed.values_list("key", flat=True))
    return sorted(found.values(), key=lambda lesson: lesson.path)


def fill(post: Post) -> None:
    """Writes the page's words into the post; a page that is gone leaves it as it was, and
    `card` refuses it when it is sent."""
    found, lessons = versions(post.source, post.source_key), _lessons_of(post)
    if not found or (post.source == Source.LESSONS and not lessons):
        return
    sides = [_side(post.source, page, lessons, code) for code, page in found.items()]
    first, hindi = sides[0], sides[1] if len(sides) > 1 else Side("", "", "")
    if (post.body, post.body_hi) != (first.body, hindi.body):
        post.body, post.body_hi = first.body, hindi.body
        post.save(update_fields=["body", "body_hi"])
    PostButton.objects.update_or_create(
        post=post,
        defaults={
            "label": first.label,
            "url": first.url,
            "label_hi": hindi.label,
            "url_hi": hindi.url,
        },
    )


# ── Its picture ──────────────────────────────────────────────────────────────────────────────


def card(post: Post, language: str) -> cards.Card | None:
    """The share card of its page in the language the post has there; None: the page is gone."""
    found = versions(post.source, post.source_key)
    if not found or (post.source == Source.LESSONS and post.is_open and not _lessons_of(post)):
        return None
    first = next(iter(found))
    in_hindi = "hi" in found and (first == "hi" or (language == "hi" and bool(post.body_hi)))
    shown, page = "hi" if in_hindi else first, found[first]
    if post.source == Source.ARTICLE:
        return cards.article_card(page, shown)
    if post.source == Source.QUESTION:
        return cards.question_card(page, shown)
    return cards.course_card(page, shown)


def picture(found: cards.Card) -> bytes:
    """The JPEG the website has already, or drawn now."""
    try:
        return card_file(found).read_bytes()
    except OSError:
        return render(found)


# ── What is new ──────────────────────────────────────────────────────────────────────────────


def _today() -> datetime:
    return timezone.now().astimezone(KOLKATA).replace(hour=0, minute=0, second=0, microsecond=0)


def _new_keys(rule: AutoRule, rows: QuerySet[Any]) -> list[UUID]:
    """Of these public pages those first published since the rule began and never noticed. A page
    with an older version in another language isn't new."""
    floor = max(rule.since, timezone.now() - FRESH)
    noticed = Noticed.objects.filter(kind=rule.kind).values("key")
    fresh = rows.filter(first_published_at__gte=floor).exclude(translation_key__in=noticed)
    keys = fresh.order_by("first_published_at").values_list("translation_key", flat=True)
    new = list(dict.fromkeys(keys))
    if not new:
        return []
    older = Page.objects.filter(translation_key__in=new, first_published_at__lt=floor)
    old = set(older.values_list("translation_key", flat=True))
    return [key for key in new if key not in old]


def _targets(rule: AutoRule) -> list[str] | None:
    """Where the rule sends to now; None when the bot can post nowhere."""
    available = posts.available_targets()
    if not available:
        return None
    if rule.targets is None:
        return [target.key for target in available if target.topic is None]
    return [target.key for target in available if target.key in rule.targets]


def _send_at(source: str) -> datetime:
    now = timezone.now()
    if source != Source.LESSONS:
        return now + CALM
    evening = _today().replace(hour=EVENING)
    return evening if evening > now + CALM else evening + timedelta(days=1)


def _remember(rule: AutoRule, keys: Iterable[UUID], post: Post | None) -> None:
    Noticed.objects.bulk_create([Noticed(kind=rule.kind, key=key, post=post) for key in keys])


def _make(rule: AutoRule, key: UUID, noticed: Iterable[UUID]) -> None:
    """`noticed`: the page itself, or the lessons of the course `key`."""
    targets = _targets(rule)
    if targets is None:
        _remember(rule, noticed, None)
        return
    post = Post.objects.create(
        kind=Post.Kind.PHOTOS, source=rule.kind, source_key=key, follows=True, targets=targets
    )
    _remember(rule, noticed, post)
    fill(post)
    if rule.mode == Mode.SEND and targets:
        post.status, post.send_at = Status.SCHEDULED, _send_at(rule.kind)
        post.save(update_fields=["status", "send_at"])


def _open_post(key: UUID) -> Post | None:
    """Of this course's lessons, not sent yet and still the bot's own words."""
    mine = Post.objects.select_for_update().filter(source=Source.LESSONS, source_key=key)
    return mine.filter(status__in=(Status.DRAFT, Status.SCHEDULED), follows=True).first()


def _is_new_today(course: UUID, today: datetime) -> bool:
    """Its own post covers the lessons it came with."""
    if Noticed.objects.filter(kind=Source.COURSE, key=course, created_at__gte=today).exists():
        return True
    return not Page.objects.filter(translation_key=course, first_published_at__lt=today).exists()


def _lessons_by_course(rule: AutoRule) -> dict[UUID, list[UUID]]:
    lessons = public_lessons_by_key(_new_keys(rule, LessonPage.objects.live()))
    above = {key: lesson.path[: -2 * Page.steplen] for key, lesson in lessons.items()}
    courses = dict(
        CoursePage.objects.filter(path__in=set(above.values())).values_list(
            "path", "translation_key"
        )
    )
    found: dict[UUID, list[UUID]] = {}
    for key, path in above.items():
        found.setdefault(courses[path], []).append(key)
    return found


def _notice_lessons(rule: AutoRule) -> None:
    today = _today()
    for course, lessons in _lessons_by_course(rule).items():
        if _is_new_today(course, today):
            _remember(rule, lessons, None)
            continue
        post = _open_post(course)
        if post is not None:
            _remember(rule, lessons, post)
            fill(post)
            continue
        recent = Q(created_at__gte=today) | Q(sent_at__gte=today)
        if not Post.objects.filter(recent, source=Source.LESSONS, source_key=course).exists():
            _make(rule, course, lessons)  # else they wait for tomorrow's


def _notice(rule_pk: int) -> None:
    with transaction.atomic():
        # locked: two workers take turns, and the second finds nothing new
        rule = AutoRule.objects.select_for_update().get(pk=rule_pk)
        if rule.mode == Mode.OFF:
            return
        if rule.kind == Source.LESSONS:
            _notice_lessons(rule)
            return
        for key in _new_keys(rule, PUBLIC[rule.kind]()):
            _make(rule, key, [key])


def _follow() -> None:
    """Posts not sent yet say what their page says now: a correction, a new translation."""
    mine = Post.objects.filter(
        status__in=(Status.DRAFT, Status.SCHEDULED),
        follows=True,
        created_at__gte=timezone.now() - FRESH,
    )
    for pk in list(mine.values_list("pk", flat=True)):
        with transaction.atomic():
            post = Post.objects.select_for_update().get(pk=pk)
            if post.is_open and post.follows:
                fill(post)


def notice() -> None:
    """The minute beat (FR-004)."""
    if not access.configured():
        return
    _follow()
    for rule in rules():
        try:
            _notice(rule.pk)
        except Exception:  # one kind that fails must not stop the others
            logger.exception("telegram: couldn't look for %s", rule.kind)


def waiting() -> QuerySet[Post]:
    """Drafts the bot made, for "Needs your attention" (FR-010)."""
    return Post.objects.filter(status=Status.DRAFT).exclude(source="")
