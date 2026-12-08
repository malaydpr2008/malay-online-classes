"""#9 Instructor spotlight (slice 009, research R12).

Instructors are the translatable `courses.Instructor` snippet; the API sends them in the page's
language (via `translation_key`) with the same allow-listed fields as course pages: never `user`.
"""

from __future__ import annotations

from typing import Any

from django.utils import translation
from wagtail import blocks
from wagtail.snippets.blocks import SnippetChooserBlock

from ..paths import DEFAULT_LANGUAGE
from .common import LibraryBlock, card_style_block, nullable, ref

MAX_INSTRUCTORS = 12
CARD_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "title": {"type": "string"},
        "bio": {"type": "string"},
        "photo": nullable(ref("Image")),
    },
    "required": ["name", "title", "bio", "photo"],
}


class InstructorSpotlightBlock(LibraryBlock):
    api_component = "InstructorSpotlightBlock"
    api_fields = {"instructors": {"type": "array", "items": CARD_SCHEMA}}

    variant = blocks.ChoiceBlock(
        choices=[("single", "Single (one, large)"), ("grid", "Grid")], default="grid"
    )
    heading = blocks.CharBlock(required=False, default="", max_length=120)
    source = blocks.ChoiceBlock(
        choices=[("chosen", "Chosen instructors"), ("all", "All instructors")], default="all"
    )
    instructors = blocks.ListBlock(
        SnippetChooserBlock("courses.Instructor"),
        default=[],
        max_num=MAX_INSTRUCTORS,
        help_text="For “Chosen instructors”, in this order (“Single” shows the first)",
    )

    card_style = card_style_block()

    class Meta:
        icon = "user"
        label = "Instructor spotlight"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from courses.api import instructor_ref
        from courses.models import Instructor
        from courses.public import localized_snippets

        data = super().get_api_representation(value, context)
        from core.languages import lead

        # one row per instructor, in any language (slice 018d: one added only in Hindi is shown)
        english = lead(Instructor.objects.all())
        if value.get("source") == "chosen":
            keys = [item.translation_key for item in value.get("instructors") or [] if item]
            found = {
                item.translation_key: item for item in english.filter(translation_key__in=keys)
            }
            people = [found[key] for key in keys if key in found]
        else:
            people = list(english.order_by("sort_order", "name")[:MAX_INSTRUCTORS])
        if value.get("variant") == "single":
            people = people[:1]
        language = translation.get_language() or DEFAULT_LANGUAGE
        served = localized_snippets(people, language)
        data["instructors"] = [
            instructor_ref(served[person.translation_key], full=True) for person in people
        ]
        return data
