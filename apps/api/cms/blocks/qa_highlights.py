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
        from wagtail.models import Page

        from qa.public import public_questions
        from qa.selectors import card_queryset, question_cards

        data = super().get_api_representation(value, context)
        limit = value.get("limit") or 4
        queryset = card_queryset(public_questions())
        if value.get("source") == "manual":
            chosen = []
            for page in value.get("questions") or []:
                if page is None:
                    continue
                english = Page.objects.filter(
                    translation_key=page.translation_key, locale__language_code=DEFAULT_LANGUAGE
                ).first()
                if english is not None:
                    chosen.append(english.pk)
            found = {q.pk: q for q in queryset.filter(pk__in=chosen)}
            questions = [found[pk] for pk in chosen if pk in found][:limit]
            data["questions"] = [q.slug for q in questions]
        else:
            questions = list(queryset.order_by("-first_published_at", "-pk")[:limit])
            data["questions"] = []
        language = translation.get_language() or DEFAULT_LANGUAGE
        data["cards"] = question_cards(questions, language)
        data["see_all_href"] = "/answers" if value.get("see_all") else None
        return data
