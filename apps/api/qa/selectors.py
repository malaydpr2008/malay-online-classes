"""Reading Questions (FR-006 to FR-008, research R4, R5). Payloads are allow-listed dicts.

Every builder starts from *English* public Questions (qa.public) and serves the live translation in
the requested language, falling back to English, as the courses API does.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db.models import (
    Case,
    Count,
    IntegerField,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce

from cms.blocks.common import image_payload
from cms.paths import DEFAULT_LANGUAGE
from courses.api import stream_api, subject_ref, translations
from courses.models import CoursePage, LessonPage, Subject, Tag
from courses.public import localized_pages, localized_snippets, public_subjects
from engagement.likes import public_counts
from engagement.models import Like
from engagement.names import short_name
from sharing import cards as share_cards
from videos.playable import playable

from .models import QuestionPage, QuestionTag
from .public import public_questions, question_path

PAGE_SIZE = 12
THROUGH_MAX = 10
RELATED_LIMIT = 4
Q_MAX = 100
THUMB_WIDTHS = (320, 480, 800)
SORTS = ("newest", "liked")


@dataclass(frozen=True)
class ListQuery:
    subject: str = ""
    tag: str = ""
    sort: str = "newest"
    q: str = ""
    page: int = 1
    through_page: bool = False


def parse(params: Any) -> ListQuery:
    try:
        page = max(1, min(int(params.get("page") or 1), 500))
    except (TypeError, ValueError):
        page = 1
    sort = params.get("sort") or "newest"
    return ListQuery(
        subject=(params.get("subject") or "").strip(),
        tag=(params.get("tag") or "").strip(),
        sort=sort if sort in SORTS else "newest",
        q=" ".join((params.get("q") or "").split())[:Q_MAX],
        page=page,
        through_page=str(params.get("through_page") or "").lower() in ("1", "true"),
    )


# ── Search (R4) ─────────────────────────────────────────────────────────────────────────────


def _terms(text: str) -> list[str]:
    """Words of letters, marks and digits: the parts PostgreSQL's `simple` parser keeps."""
    words, current = [], []
    for char in unicodedata.normalize("NFC", text.casefold()):
        if unicodedata.category(char)[0] in "LMN":
            current.append(char)
        elif current:
            words.append("".join(current))
            current = []
    if current:
        words.append("".join(current))
    return words[:10]


def _tsquery(text: str) -> str | None:
    """All words must match; the last one may be unfinished (prefix), as people type."""
    words = _terms(text)
    if not words:
        return None
    return " & ".join([*words[:-1], f"{words[-1]}:*"])


def search_ranks(text: str, language: str) -> dict[Any, float]:
    """translation_key → best rank over the English page and its translation in `language`."""
    raw = _tsquery(text)
    if raw is None:
        return {}
    query = SearchQuery(raw, search_type="raw", config="simple")
    vector = SearchVector("title", weight="A", config="simple") + SearchVector(
        "question", weight="B", config="simple"
    )
    keys = public_questions().values("translation_key")
    rows = (
        QuestionPage.objects.live()
        .filter(translation_key__in=keys, locale__language_code__in={DEFAULT_LANGUAGE, language})
        .annotate(rank=SearchRank(vector, query))
        .filter(rank__gt=0)
        .values_list("translation_key", "rank")
    )
    ranks: dict[Any, float] = {}
    for key, rank in rows:
        ranks[key] = max(rank, ranks.get(key, 0.0))
    return ranks


# ── Cards ───────────────────────────────────────────────────────────────────────────────────


def question_cards(questions: list[QuestionPage], language: str) -> list[dict[str, Any]]:
    """Cards for English public Questions, in the given order, served in `language`."""
    if not questions:
        return []
    ids = [question.pk for question in questions]
    served = localized_pages(questions, language)
    subjects = localized_snippets([question.subject for question in questions], language)
    links = (
        QuestionTag.objects.filter(page_id__in=ids)
        .select_related("tag")
        .order_by("sort_order", "pk")
    )
    tags_of: dict[int, list[Tag]] = {}
    for link in links:
        tags_of.setdefault(link.page_id, []).append(link.tag)
    tag_names = localized_snippets([tag for tags in tags_of.values() for tag in tags], language)
    likes = public_counts(QuestionPage, ids)
    cards = []
    for question in questions:
        page, fallback = served[question.translation_key]
        video = question.video
        cards.append(
            {
                "key": question.translation_key,
                "slug": question.slug,
                "title": page.title,
                "subject": subject_ref(subjects[question.subject.translation_key]),
                "tags": [
                    {"slug": tag.slug, "name": tag_names[tag.translation_key].name}
                    for tag in tags_of.get(question.pk, [])
                ],
                "thumbnail": image_payload(video.poster, "", THUMB_WIDTHS) if video else None,
                "duration_seconds": video.duration_seconds if video else None,
                "published_at": question.first_published_at,
                "like_count": likes[question.pk],
                "path": question_path(question),
                "fallback": fallback,
            }
        )
    return cards


def card_queryset(queryset: QuerySet[QuestionPage]) -> QuerySet[QuestionPage]:
    return queryset.select_related("subject", "video", "video__poster", "locale")


# ── List ────────────────────────────────────────────────────────────────────────────────────


def _filtered(query: ListQuery) -> QuerySet[QuestionPage]:
    questions = public_questions()
    if query.subject:
        questions = questions.filter(subject__slug=query.subject)
    if query.tag:
        questions = questions.filter(question_tags__tag__slug=query.tag)
    return questions.distinct()


def _with_likes(questions: QuerySet[QuestionPage]) -> QuerySet[QuestionPage]:
    content_type = ContentType.objects.get_for_model(QuestionPage)
    likes = (
        Like.objects.filter(content_type=content_type, object_id=OuterRef("pk"))
        .order_by()
        .values("object_id")
        .annotate(total=Count("id"))
        .values("total")
    )
    return questions.annotate(
        likes=Coalesce(Subquery(likes, output_field=IntegerField()), Value(0))
    )


def _facets(language: str) -> dict[str, list[dict[str, Any]]]:
    """Subjects and tags that have public Questions, with counts (all Questions, not filtered)."""
    public = public_questions()
    subject_rows = dict(
        public.order_by()
        .values("subject_id")
        .annotate(n=Count("pk"))
        .values_list("subject_id", "n")
    )
    subjects = list(public_subjects().filter(pk__in=subject_rows).order_by("sort_order", "name"))
    served_subjects = localized_snippets(subjects, language)
    tag_rows = dict(
        QuestionTag.objects.filter(page__in=public)
        .order_by()
        .values("tag_id")
        .annotate(n=Count("page_id", distinct=True))
        .values_list("tag_id", "n")
    )
    tags = list(Tag.objects.filter(pk__in=tag_rows).order_by("name"))
    served_tags = localized_snippets(tags, language)
    return {
        "subjects": [
            {
                "value": s.slug,
                "label": served_subjects[s.translation_key].name,
                "count": subject_rows[s.pk],
            }
            for s in subjects
        ],
        "tags": [
            {"value": t.slug, "label": served_tags[t.translation_key].name, "count": tag_rows[t.pk]}
            for t in tags
        ],
    }


def list_payload(params: Any, language: str) -> dict[str, Any]:
    query = parse(params)
    questions = _filtered(query)
    end = query.page * PAGE_SIZE
    # "Load more" without JavaScript: pages 1 to `page` at once (max 10 pages), as the catalog
    start = 0 if query.through_page and query.page <= THROUGH_MAX else end - PAGE_SIZE
    if query.q:
        ranks = search_ranks(query.q, language)
        # sort on three columns, then load only the cards shown (a common word matches hundreds)
        rows = list(
            questions.filter(translation_key__in=list(ranks)).values_list(
                "pk", "translation_key", "first_published_at"
            )
        )
        rows.sort(key=lambda r: (-ranks[r[1]], -r[2].timestamp(), -r[0]))
        ids = [r[0] for r in rows[start:end]]
        found = {p.pk: p for p in card_queryset(QuestionPage.objects.filter(pk__in=ids))}
        total, chosen = len(rows), [found[pk] for pk in ids]
    else:
        if query.sort == "liked":
            ordered = _with_likes(questions).order_by("-likes", "-first_published_at", "-pk")
        else:
            ordered = questions.order_by("-first_published_at", "-pk")
        total = questions.count()
        chosen = list(card_queryset(ordered)[start:end])
    return {
        "count": total,
        "next_page": query.page + 1 if end < total else None,
        "results": question_cards(chosen, language),
        "facets": _facets(language),
    }


# ── Detail ──────────────────────────────────────────────────────────────────────────────────


def related(question: QuestionPage, language: str) -> list[dict[str, Any]]:
    """Most shared tags, then same subject, then newest; never itself (R5). One query."""
    tag_ids = list(QuestionTag.objects.filter(page=question).values_list("tag_id", flat=True))
    shared = (
        QuestionTag.objects.filter(page_id=OuterRef("pk"), tag_id__in=tag_ids)
        .order_by()
        .values("page_id")
        .annotate(n=Count("id"))
        .values("n")
    )
    rows = (
        public_questions()
        .exclude(pk=question.pk)
        .annotate(
            shared_n=Coalesce(Subquery(shared, output_field=IntegerField()), Value(0)),
            same_subject=Case(
                When(subject_id=question.subject_id, then=Value(1)),
                default=Value(0),
                output_field=IntegerField(),
            ),
        )
        .filter(Q(shared_n__gt=0) | Q(same_subject=1))
        .order_by("-shared_n", "-same_subject", "-first_published_at", "-pk")
    )
    return question_cards(list(card_queryset(rows)[:RELATED_LIMIT]), language)


def _related_content(question: QuestionPage, language: str) -> dict[str, Any] | None:
    """The linked course or lesson, only while it is public."""
    from courses.api import course_cards, lesson_ref
    from courses.models import course_of
    from courses.public import public_courses, public_lessons_by_key

    page = question.related_page.specific if question.related_page else None
    if isinstance(page, CoursePage):
        course = public_courses().filter(translation_key=page.translation_key).first()
        if course is None:
            return None
        return {"kind": "course", "course": course_cards([course], language)[0], "lesson": None}
    if isinstance(page, LessonPage):
        lesson = public_lessons_by_key([page.translation_key]).get(page.translation_key)
        course = course_of(lesson) if lesson else None
        if lesson is None or course is None:
            return None
        served = localized_pages([lesson], language)[lesson.translation_key][0]
        return {
            "kind": "lesson",
            "course": course_cards([course.specific], language)[0],
            "lesson": lesson_ref(lesson, served, course.specific),
        }
    return None


def asked_by(question: QuestionPage) -> str | None:
    """Only with the learner's consent, and only while their account is active (R8)."""
    suggestion = question.source_suggestion
    if suggestion is None or not suggestion.credit_consent or not suggestion.user.is_active:
        return None
    return short_name(suggestion.user.full_name)


def detail_payload(question: QuestionPage, language: str) -> dict[str, Any]:
    served, fallback = localized_pages([question], language)[question.translation_key]
    card = question_cards([question], language)[0]
    path = question_path(question)
    return {
        **card,
        "fallback": fallback,
        "content_locale": served.locale.language_code,
        "question": served.question,
        "video": playable(question.video, title=served.title),
        "answer": stream_api(served.answer),
        "related_content": _related_content(question, language),
        "related": related(question, language),
        "asked_by": asked_by(question),
        "allow_comments": question.allow_comments,
        "seo": {
            "title": served.seo_title or served.title,
            "description": served.search_description or served.question[:160],
            "noindex": False,
            "image": share_cards.seo_image(share_cards.question_card(question, language)),
        },
        "translations": translations(question, path),
    }


def subject_choices(language: str) -> list[dict[str, str]]:
    """Every public subject, for the suggestion form's optional subject."""
    subjects = list(public_subjects().order_by("sort_order", "name"))
    served = localized_snippets(subjects, language)
    return [{"value": s.slug, "label": served[s.translation_key].name} for s in subjects]


def subject_by_slug(slug: str) -> Subject | None:
    return public_subjects().filter(slug=slug).first() if slug else None
