"""#8 Q&A highlights (007 research R12).

The API resolves the cards (public Questions only, in the request's language), so the web block
stays a server component without data fetching. Page streams only, not lessons.
"""

from __future__ import annotations

from typing import Any

from django.utils import translation
from wagtail import blocks

from ..paths import DEFAULT_LANGUAGE
from .common import LibraryBlock

CARD_SCHEMA = {"$ref": "#/components/schemas/QuestionCard"}


class QaHighlightsBlock(LibraryBlock):
    api_component = "QaHighlightsBlock"
    api_fields = {
        "questions": {"type": "array", "items": {"type": "string"}, "description": "Slugs"},
        "cards": {"type": "array", "items": CARD_SCHEMA},
        "see_all_href": {"type": ["string", "null"]},
    }

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    source = blocks.ChoiceBlock(
        choices=[("latest", "Latest answers"), ("manual", "Chosen questions")], default="latest"
    )
    questions = blocks.ListBlock(
        blocks.PageChooserBlock(page_type="qa.QuestionPage"),
        default=[],
        max_num=6,
        help_text="For “Chosen questions”, in this order",
    )
    limit = blocks.IntegerBlock(min_value=3, max_value=6, default=4)
    see_all = blocks.BooleanBlock(required=False, default=True, help_text="Link to all answers")

    class Meta:
        icon = "help"
        label = "Q&A highlights"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from qa.public import public_questions
        from qa.selectors import card_queryset, question_cards

        data = super().get_api_representation(value, context)
        limit = value.get("limit") or 4
        queryset = card_queryset(public_questions())
        if value.get("source") == "manual":
            # any version chosen stands for its Question's public row (slice 018d: both ways)
            chosen = [page.translation_key for page in value.get("questions") or [] if page]
            found = {q.translation_key: q for q in queryset.filter(translation_key__in=chosen)}
            questions = [found[key] for key in chosen if key in found][:limit]
            data["questions"] = [q.slug for q in questions]
        else:
            questions = list(queryset.order_by("-first_published_at", "-pk")[:limit])
            data["questions"] = []
        language = translation.get_language() or DEFAULT_LANGUAGE
        data["cards"] = question_cards(questions, language)
        data["see_all_href"] = "/answers" if value.get("see_all") else None
        return data
