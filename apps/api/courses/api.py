"""Payload builders for the courses API (contracts/courses-api.md).

Every builder starts from public content (courses.public: one lead row per item, English when it
exists) and serves the live version in the requested language, falling back to the other language
with `fallback: true` and `content_locale` naming the language shown (slice 018d: both ways).
Call them inside `translation.override(language)` (rich text links are localised).
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from typing import Any

from wagtail.documents.models import Document
from wagtail.models import Page

from cms.blocks.common import image_payload
from cms.paths import section_page_id
from core.languages import shown_language
from search import related as related_search
from search.results import rows as search_rows
from sharing import cards as share_cards
from videos.playable import playable

from .models import (
    AUTO_COMPLETE_AT,
    ChapterPage,
    CourseInstructor,
    CoursePage,
    CoursesIndexPage,
    LearningPath,
    LessonPage,
    PathItem,
)
from .paths import course_path, learning_path_path, lesson_path
from .public import (
    course_tree,
    localized_pages,
    localized_snippets,
    public_courses,
    public_lessons,
)
from .toc import add_heading_ids
from .video import lesson_video

COVER_WIDTHS = (480, 800, 1200, 1600)
RELATED_COURSES = 4


def stream_api(stream: Any) -> list[dict[str, Any]]:
    return list(stream.stream_block.get_api_representation(stream)) if stream else []


def translations(page: Page, path: str) -> list[dict[str, str]]:
    languages = (
        Page.objects.live()
        .filter(translation_key=page.translation_key)
        .values_list("locale__language_code", flat=True)
    )
    return [{"locale": code, "path": path} for code in sorted(set(languages))]


# ── Shared shapes ──────────────────────────────────────────────────────────────────────────


def document_ref(document: Document) -> dict[str, Any]:
    filename = os.path.basename(document.file.name)
    size = document.file_size
    if size is None:
        try:
            size = document.file.size
        except OSError:
            size = 0
    return {
        "title": document.title,
        "url": f"/api/v1/documents/{document.pk}/{filename}",
        "extension": document.file_extension.lower(),
        "size_bytes": size or 0,
    }


def subject_ref(subject: Any) -> dict[str, Any]:
    return {
        "slug": subject.slug,
        "name": subject.name,
        "colour": subject.colour,
        "icon": subject.icon,
    }


def instructor_ref(instructor: Any, full: bool = False) -> dict[str, Any]:
    photo = (
        image_payload(instructor.photo, instructor.name, (160, 320)) if instructor.photo else None
    )
    data = {"name": instructor.name, "title": instructor.title, "photo": photo}
    if full:
        data["bio"] = instructor.bio
    return data


def course_cards(courses: Iterable[CoursePage], language: str) -> list[dict[str, Any]]:
    """Cards for English public courses, in the given order, served in `language`."""
    courses = list(courses)
    if not courses:
        return []
    ids = [course.pk for course in courses]
    links = CourseInstructor.objects.filter(page_id__in=ids).select_related("instructor")
    names: dict[int, list[str]] = {}
    for link in links.order_by("sort_order"):
        names.setdefault(link.page_id, []).append(link.instructor.name)
    served = localized_pages(courses, language)
    subjects = localized_snippets([course.subject for course in courses], language)
    from engagement.likes import public_counts  # engagement builds on courses

    like_counts = public_counts(CoursePage, courses)
    cards = []
    for course in courses:
        page, fallback = served[course.translation_key]
        subject = subjects[course.subject.translation_key]
        cards.append(
            {
                "key": course.translation_key,
                "slug": course.slug,
                "title": page.title,
                "subtitle": page.subtitle,
                "short_description": page.short_description,
                "format": course.format,
                "level": course.level,
                "content_language": course.content_language,
                "cover": image_payload(course.cover, page.cover_alt, COVER_WIDTHS),
                "subject": subject_ref(subject),
                "instructors": names.get(course.pk, []),
                "lesson_count": page.lesson_count,
                "total_minutes": page.total_minutes,
                "featured": course.featured,
                "path": course_path(course),
                "fallback": fallback,
                "content_locale": shown_language(page),
                "like_count": like_counts[course.pk],
            }
        )
    return cards


def card_queryset(queryset: Any) -> Any:
    return queryset.select_related("subject", "cover", "locale")


def lesson_ref(
    lesson: LessonPage, served: LessonPage, course: CoursePage, *, fallback: bool = False
) -> dict[str, Any]:
    return {
        "key": lesson.translation_key,
        "slug": lesson.slug,
        "title": served.title,
        "kind": lesson.kind,
        "duration_minutes": served.duration_minutes,
        "path": lesson_path(lesson, course),
        "content_locale": shown_language(served),
        "fallback": fallback,
    }


def curriculum(
    course: CoursePage, language: str
) -> tuple[list[dict[str, Any]], list[tuple[LessonPage, LessonPage, ChapterPage]]]:
    """Public chapters with their public lessons; plus the flat reading order. The chapters and
    lessons are the union of the course's versions (slice 018d R4): a lesson that exists in one
    language only is listed in its place, with `content_locale` saying which."""
    tree = course_tree(course)
    chapters = [chapter for chapter, _ in tree]
    lessons = [lesson for _, chapter_lessons in tree for lesson in chapter_lessons]
    served_chapters = localized_pages(chapters, language)
    served_lessons = localized_pages(lessons, language)
    out, order = [], []
    for chapter, chapter_lessons in tree:
        served_chapter, chapter_fallback = served_chapters[chapter.translation_key]
        refs = []
        for lesson in chapter_lessons:
            served, fallback = served_lessons[lesson.translation_key]
            refs.append(lesson_ref(lesson, served, course, fallback=fallback))
            order.append((lesson, served, chapter))
        out.append(
            {
                "slug": chapter.slug,
                "title": served_chapter.title,
                "summary": served_chapter.summary,
                "content_locale": shown_language(served_chapter),
                "fallback": chapter_fallback,
                "lessons": refs,
            }
        )
    return out, order


def path_cards(paths: Iterable[LearningPath], language: str) -> list[dict[str, Any]]:
    paths = list(paths)
    if not paths:
        return []
    served = localized_snippets(paths, language)
    public_keys = set(public_courses().values_list("translation_key", flat=True))
    items = PathItem.objects.filter(path__in=paths).select_related("course")
    served_paths = LearningPath.objects.filter(pk__in=[p.pk for p in served.values()])
    locales = dict(served_paths.values_list("pk", "locale__language_code"))
    minutes: dict[int, int] = {}
    counts: dict[int, int] = {}
    for item in items:
        if item.course.translation_key in public_keys:
            minutes[item.path_id] = minutes.get(item.path_id, 0) + item.course.total_minutes
            counts[item.path_id] = counts.get(item.path_id, 0) + 1
    cards = []
    for path in paths:
        page = served[path.translation_key]
        cover = image_payload(path.cover, page.cover_alt, COVER_WIDTHS) if path.cover else None
        cards.append(
            {
                "key": path.translation_key,
                "slug": path.slug,
                "title": page.title,
                "description": page.description,
                "cover": cover,
                "level": path.level,
                "course_count": counts.get(path.pk, 0),
                "estimated_hours": round(minutes.get(path.pk, 0) / 30) / 2,  # nearest 0.5 h
                "total_minutes": minutes.get(path.pk, 0),
                "path": learning_path_path(path),
                "fallback": locales.get(page.pk) != language,
                "content_locale": locales.get(page.pk) or shown_language(page),
            }
        )
    return cards


def seo(served: Page, description: str, card: share_cards.Card) -> dict[str, Any]:
    """Preview image: always the branded card (slice 008, research R3)."""
    return {
        "title": served.seo_title or served.title,
        "description": served.search_description or description,
        "noindex": False,
        "image": share_cards.seo_image(card),
    }


# ── Course landing ─────────────────────────────────────────────────────────────────────────


def course_trailer(course: CoursePage, title: str) -> dict[str, Any] | None:
    """The course trailer (004 FR-025), played through the embed page."""
    data = playable(course.trailer, title=title)
    if data is None or course.trailer is None:
        return None
    return {**data, "embed_url": f"/embed/video/{course.trailer.embed_token}"}


def _ordered(rows: Iterable[Any]) -> list[Any]:
    """Inline rows (Orderable) in their editor order; works on a stored page and on an unsaved
    draft's in-memory rows alike."""
    return sorted(rows, key=lambda row: (row.sort_order is None, row.sort_order or 0, row.pk or 0))


def course_payload(course: CoursePage, language: str) -> dict[str, Any]:
    served, fallback = localized_pages([course], language)[course.translation_key]
    card = course_cards([course], language)[0]
    chapters, order = curriculum(course, language)
    first = order[0] if order else None
    # the page's own relations, so an admin preview shows the draft's choices (slice 018d US3)
    links = _ordered(course.course_instructors.all())
    instructors = localized_snippets([link.instructor for link in links], language)
    tags = localized_snippets(
        [link.tag for link in course.course_tags.select_related("tag")], language
    )
    resources = _ordered(course.course_resources.all())
    related_ids = [link.course_id for link in _ordered(course.related_courses.all())]
    manual = list(public_courses().filter(pk__in=related_ids).values_list("pk", "translation_key"))
    manual_keys = [key for pk in related_ids for found_pk, key in manual if found_pk == pk]
    # slice 010 (FR-019): the Editor's choices first, then the most similar public courses, up to 4
    related_keys = related_search.fill(
        manual_keys, "course", course.translation_key, RELATED_COURSES
    )
    related_qs = {
        c.translation_key: c
        for c in card_queryset(public_courses().filter(translation_key__in=related_keys))
    }
    related = [related_qs[key] for key in related_keys if key in related_qs]
    from .public import public_paths

    containing = public_paths().filter(items__course__translation_key=course.translation_key)
    containing = LearningPath.objects.filter(pk__in=containing.values("pk"))
    path = course_path(course)
    faq = [
        {"question": item["value"]["question"], "answer_html": item["value"]["answer"]}
        for item in stream_api(served.faq)
    ]
    return {
        **card,
        "page_id": served.pk,  # the version shown: its editor (018b)
        "fallback": fallback,
        "content_locale": shown_language(served),
        "about": stream_api(served.about),
        "outcomes": [child.value for child in served.outcomes],
        "prerequisites": [child.value for child in served.prerequisites],
        "audience": [child.value for child in served.audience],
        "tags": [{"slug": tag.slug, "name": tag.name} for tag in tags.values()],
        "instructors_full": [instructor_ref(i, full=True) for i in instructors.values()],
        "faq": faq,
        "trailer": course_trailer(course, served.title),
        "resources": [document_ref(r.document) for r in resources],
        "chapters": chapters,
        "first_lesson": (
            lesson_ref(*first[:2], course, fallback=shown_language(first[1]) != language)
            if first
            else None
        ),
        "related": course_cards(related, language),
        "paths": path_cards(containing, language),
        "content_updated_at": served.content_updated_at,
        "seo": seo(served, served.short_description, share_cards.course_card(course, language)),
        "translations": translations(course, path),
    }


# ── Lesson reader ──────────────────────────────────────────────────────────────────────────


def lesson_payload(course: CoursePage, lesson_slug: str, language: str) -> dict[str, Any] | None:
    chapters, order = curriculum(course, language)
    index = next((i for i, (lesson, _, _) in enumerate(order) if lesson.slug == lesson_slug), None)
    if index is None:
        return None
    lesson, served, chapter = order[index]
    fallback = served.pk == lesson.pk and language != lesson.locale.language_code
    served_course, course_fallback = localized_pages([course], language)[course.translation_key]
    served_chapter = localized_pages([chapter], language)[chapter.translation_key][0]
    body = stream_api(served.body)
    toc = add_heading_ids(body)
    resources = _ordered(lesson.lesson_resources.all())

    def ref(i: int) -> dict[str, Any] | None:
        if 0 <= i < len(order):
            shown = order[i][1]
            return lesson_ref(
                order[i][0], shown, course, fallback=shown_language(shown) != language
            )
        return None

    path = lesson_path(lesson, course)
    return {
        "page_id": served.pk,  # the lesson version shown: its editor (018b)
        "course": {
            "key": course.translation_key,
            "slug": course.slug,
            "title": served_course.title,
            "format": course.format,
            "path": course_path(course),
            "fallback": course_fallback,
            "content_locale": shown_language(served_course),
        },
        "chapter": {
            "slug": chapter.slug,
            "title": served_chapter.title,
            "content_locale": shown_language(served_chapter),
        },
        "lesson": {
            "key": lesson.translation_key,
            "slug": lesson.slug,
            "title": served.title,
            "kind": lesson.kind,
            "auto_complete_at": AUTO_COMPLETE_AT[lesson.kind],
            "duration_minutes": served.duration_minutes,
            "about_video": served.about_video,
            "body": body,
            "toc": toc,
            "resources": [document_ref(r.document) for r in resources],
            "allow_comments": lesson.allow_comments,
            "content_locale": shown_language(served),
            "fallback": fallback,
            "published_at": served.first_published_at,
            "video": lesson_video(lesson, served, language),
            # slice 010 (FR-021): answered Questions about this topic, when any is close enough
            "related_questions": search_rows(
                "question", related_search.lesson_questions(lesson.translation_key), language
            ),
        },
        "prev": ref(index - 1),
        "next": ref(index + 1),
        "position": index + 1,
        "total": len(order),
        "curriculum": chapters,
        "seo": seo(
            served,
            served_course.short_description,
            share_cards.lesson_card(lesson, language, course),
        ),
        "translations": translations(lesson, path),
    }


def masterclass_payload(course: CoursePage, language: str) -> dict[str, Any] | None:
    """Course facts + its one video lesson for the masterclass page (004 FR-023)."""
    lessons = public_lessons(course)
    if course.format != "masterclass" or not lessons:
        return None
    lesson = lesson_payload(course, lessons[0].slug, language)
    if lesson is None or lesson["lesson"]["video"] is None:
        return None
    return {"course": course_payload(course, language), "lesson": lesson["lesson"]}


def course_paths_payload() -> list[dict[str, Any]]:
    """Public course and lesson slugs (generateStaticParams)."""
    result = []
    for course in public_courses().order_by("path"):
        result.append(
            {
                "course": course.slug,
                "lessons": [lesson.slug for lesson in public_lessons(course)],
                "last_published_at": course.last_published_at,
            }
        )
    return result


__all__ = [
    "course_cards",
    "course_paths_payload",
    "course_payload",
    "document_ref",
    "lesson_payload",
    "masterclass_payload",
    "path_cards",
]


# ── Catalog and subjects ───────────────────────────────────────────────────────────────────


def catalog_payload(params: Any, language: str) -> dict[str, Any]:
    from . import catalog

    query = catalog.parse(params)
    courses, count, next_page = catalog.results(query)
    return {
        "page_id": section_page_id(CoursesIndexPage, language),  # /courses' editor (018b)
        "count": count,
        "page": query.page,
        "next_page": next_page,
        "results": course_cards(courses, language),
        "facets": catalog.facet_counts(query, language),
        "applied": {**query.applied, "sort": query.sort, "q": query.q},
    }


def rows_payload(language: str) -> dict[str, Any]:
    from .public import public_paths, public_subjects

    recommended = ["-featured", "sort_priority", "-first_published_at", "pk"]
    courses = card_queryset(public_courses())
    featured = list(courses.filter(featured=True).order_by(*recommended)[:12])
    subjects = list(public_subjects())
    names = localized_snippets(subjects, language)
    rows = []
    for subject in subjects:
        in_subject = courses.filter(subject__translation_key=subject.translation_key).order_by(
            *recommended
        )
        total = in_subject.count()
        if total:
            rows.append(
                {
                    "subject": subject_ref(names[subject.translation_key]) | {"slug": subject.slug},
                    "courses": course_cards(in_subject[:12], language),
                    "total": total,
                }
            )
    return {
        "featured": course_cards(featured, language),
        "paths": path_cards(public_paths()[:6], language),
        "subjects": rows,
    }


def subject_payload(subject: Any, language: str, *, full: bool) -> dict[str, Any]:
    from .paths import subject_path

    served = localized_snippets([subject], language)[subject.translation_key]
    data = {
        **subject_ref(served),
        "slug": subject.slug,
        "short_description": served.short_description,
        "course_count": public_courses()
        .filter(subject__translation_key=subject.translation_key)
        .count(),
        "fallback": shown_language(served) != language,
        "content_locale": shown_language(served),
    }
    if full:
        path = subject_path(subject)
        data["intro"] = stream_api(served.intro)
        data["seo"] = {
            "title": served.name,
            "description": served.short_description,
            "noindex": False,
            "image": share_cards.seo_image(share_cards.subject_card(subject, language)),
        }
        data["translations"] = [
            {"locale": code, "path": path}
            for code in sorted(
                set(
                    type(subject)
                    .objects.filter(translation_key=subject.translation_key)
                    .values_list("locale__language_code", flat=True)
                )
            )
        ]
    return data


# ── Learning paths ─────────────────────────────────────────────────────────────────────────


def learning_path_payload(path: LearningPath, language: str) -> dict[str, Any]:
    """A path with its public courses in order and each step's note (US4)."""
    served = localized_snippets([path], language)[path.translation_key]
    card = path_cards([path], language)[0]
    # by item, not row: a step may point at either language's version of a course (slice 018d)
    public = {course.translation_key: course for course in card_queryset(public_courses())}
    # pk breaks ties: items saved outside the admin form have no sort_order (a flaky test showed it)
    items = [
        item
        for item in served.items.select_related("course").order_by("sort_order", "pk")
        if item.course.translation_key in public
    ]
    cards = {
        c["slug"]: c
        for c in course_cards([public[i.course.translation_key] for i in items], language)
    }
    url = learning_path_path(path)
    languages = LearningPath.objects.filter(
        translation_key=path.translation_key, live=True
    ).values_list("locale__language_code", flat=True)
    return {
        **card,
        "items": [
            {"course": cards[public[item.course.translation_key].slug], "note": item.note}
            for item in items
        ],
        "seo": {
            "title": served.title,
            "description": served.description,
            "noindex": False,
            "image": share_cards.seo_image(share_cards.path_card(path, language)),
        },
        "translations": [{"locale": code, "path": url} for code in sorted(set(languages))],
    }
