"""#6 Course carousel and #7 Learning-path showcase (research R14).

The API resolves the cards (public courses only, in the request's language), so the web blocks
stay server components without data fetching. Page streams only, not lessons (FR-026).
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.utils import translation
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError
from wagtail.snippets.blocks import SnippetChooserBlock

from ..paths import DEFAULT_LANGUAGE
from .common import LibraryBlock

CARD_SCHEMA = {"$ref": "#/components/schemas/CourseCard"}
PATH_SCHEMA = {
    "allOf": [
        {"$ref": "#/components/schemas/PathCard"},
        {
            "type": "object",
            "properties": {"courses": {"type": "array", "items": CARD_SCHEMA}},
            "required": ["courses"],
        },
    ]
}
SOURCES = [
    ("featured", "Featured courses"),
    ("newest", "Newest courses"),
    ("subject", "A subject"),
    ("tag", "A tag"),
    ("manual", "Chosen courses"),
]
RECOMMENDED = ["-featured", "sort_priority", "-first_published_at", "pk"]


def _language() -> str:
    return translation.get_language() or DEFAULT_LANGUAGE


def _source_object(obj: Any) -> Any:
    """Snippet choosers may hold a translation; filters use the English source."""
    if obj is None:
        return None
    return (
        type(obj)
        .objects.filter(translation_key=obj.translation_key, locale__language_code=DEFAULT_LANGUAGE)
        .first()
    )


class CourseCarouselBlock(LibraryBlock):
    api_component = "CourseCarouselBlock"
    api_fields = {
        "subject": {"type": ["string", "null"], "description": "Subject slug"},
        "tag": {"type": ["string", "null"], "description": "Tag slug"},
        "courses": {"type": "array", "items": {"type": "string"}, "description": "Course slugs"},
        "cards": {"type": "array", "items": CARD_SCHEMA},
        "see_all_href": {"type": ["string", "null"]},
    }

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    source = blocks.ChoiceBlock(choices=SOURCES, default="featured")
    subject = SnippetChooserBlock("courses.Subject", required=False)
    tag = SnippetChooserBlock("courses.Tag", required=False)
    courses = blocks.ListBlock(
        blocks.PageChooserBlock(page_type="courses.CoursePage"),
        default=[],
        max_num=12,
        help_text="For “Chosen courses”",
    )
    limit = blocks.IntegerBlock(min_value=3, max_value=12, default=8)
    card_size = blocks.ChoiceBlock(
        choices=[("s", "Small"), ("m", "Medium"), ("l", "Large")], default="m"
    )
    see_all = blocks.BooleanBlock(required=False, default=True, help_text="Link to the catalog")

    class Meta:
        icon = "list-ul"
        label = "Course carousel"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        source = value.get("source")
        missing = {
            "subject": "subject" if source == "subject" and not value.get("subject") else None,
            "tag": "tag" if source == "tag" and not value.get("tag") else None,
            "courses": "courses" if source == "manual" and not value.get("courses") else None,
        }
        errors = {
            name: ValidationError("Choose one for this source.")
            for name, problem in missing.items()
            if problem
        }
        if errors:
            raise StructBlockValidationError(block_errors=errors)
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from wagtail.models import Page

        from courses.api import card_queryset, course_cards
        from courses.paths import subject_path
        from courses.public import public_courses

        data = super().get_api_representation(value, context)
        limit = value.get("limit") or 8
        source = value.get("source") or "featured"
        queryset = card_queryset(public_courses())
        see_all: str | None = "/courses"
        if source == "manual":
            chosen = []
            for page in value.get("courses") or []:
                if page is None:
                    continue
                english = Page.objects.filter(
                    translation_key=page.translation_key, locale__language_code=DEFAULT_LANGUAGE
                ).first()
                if english is not None:
                    chosen.append(english.pk)
            found = {course.pk: course for course in queryset.filter(pk__in=chosen)}
            courses = [found[pk] for pk in chosen if pk in found][:limit]
        else:
            if source == "featured":
                queryset = queryset.filter(featured=True).order_by(*RECOMMENDED)
            elif source == "newest":
                queryset = queryset.order_by("-first_published_at", "pk")
                see_all = "/courses?sort=newest"
            elif source == "subject":
                subject = _source_object(value.get("subject"))
                queryset = queryset.filter(subject=subject).order_by(*RECOMMENDED)
                see_all = subject_path(subject) if subject else "/courses"
            elif source == "tag":
                tag = _source_object(value.get("tag"))
                queryset = queryset.filter(course_tags__tag=tag).distinct().order_by(*RECOMMENDED)
            courses = list(queryset[:limit])
        subject, tag = _source_object(value.get("subject")), _source_object(value.get("tag"))
        data["subject"] = subject.slug if subject else None
        data["tag"] = tag.slug if tag else None
        data["courses"] = [course.slug for course in courses] if source == "manual" else []
        data["cards"] = course_cards(courses, _language())
        data["see_all_href"] = see_all if value.get("see_all") else None
        return data


class PathShowcaseBlock(LibraryBlock):
    api_component = "PathShowcaseBlock"
    api_fields = {"paths": {"type": "array", "items": PATH_SCHEMA}}

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    variant = blocks.ChoiceBlock(
        choices=[("stepper", "Stepper"), ("cards", "Cards")], default="cards"
    )
    # may be empty (renders nothing): the default home places it before any path exists (016 R10)
    paths = blocks.ListBlock(
        SnippetChooserBlock("courses.LearningPath"),
        min_num=0,
        max_num=6,
        help_text="Shown in this order; the section is hidden while none is public",
    )

    class Meta:
        icon = "list-ol"
        label = "Learning-path showcase"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from courses.api import learning_path_payload, path_cards

        data = super().get_api_representation(value, context)
        language = _language()
        out = []
        for chosen in value.get("paths") or []:
            path = _source_object(chosen)
            if path is None or not path.live:
                continue
            detail = learning_path_payload(path, language)
            card = path_cards([path], language)[0]
            out.append({**card, "courses": [step["course"] for step in detail["items"]]})
        data["paths"] = out
        return data
