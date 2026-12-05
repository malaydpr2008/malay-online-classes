"""#37 Article list (slice 018, specs/018-blog/contracts/blocks.md).

The API resolves the cards through the blog's public rules (`blog.public.listed`) in the request's
language, so the web block stays a server component. While the blog of that language is a draft
the list is empty and the block renders nothing (the home row appears once the blog is live).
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

CARD_SCHEMA = {"$ref": "#/components/schemas/ArticleCard"}
SOURCES = [
    ("latest", "Latest articles"),
    ("category", "A category"),
    ("tag", "A tag"),
    ("manual", "Chosen articles"),
]


class ArticleListBlock(LibraryBlock):
    api_component = "ArticleListBlock"
    api_fields = {
        "category": {"type": ["string", "null"], "description": "Category slug"},
        "tag": {"type": ["string", "null"], "description": "Tag slug"},
        "articles": {"type": "array", "items": {"type": "string"}, "description": "Article slugs"},
        "cards": {"type": "array", "items": CARD_SCHEMA},
        "more_href": {"type": ["string", "null"], "description": "Locale-less list path"},
    }

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    source = blocks.ChoiceBlock(choices=SOURCES, default="latest")
    category = SnippetChooserBlock("blog.BlogCategory", required=False)
    tag = SnippetChooserBlock("courses.Tag", required=False)
    articles = blocks.ListBlock(
        blocks.PageChooserBlock(page_type="blog.ArticlePage"),
        default=[],
        max_num=6,
        help_text="For “Chosen articles”, shown in this order",
    )
    count = blocks.IntegerBlock(min_value=3, max_value=6, default=3)
    layout = blocks.ChoiceBlock(choices=[("grid", "Grid"), ("list", "List")], default="grid")
    more_link = blocks.BooleanBlock(
        required=False, default=True, help_text="A “More articles” link to the blog list"
    )

    class Meta:
        icon = "doc-full"
        label = "Article list"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        source = value.get("source")
        missing = {
            "category": source == "category" and not value.get("category"),
            "tag": source == "tag" and not value.get("tag"),
            "articles": source == "manual" and not value.get("articles"),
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
        from blog import public
        from blog.api import cards
        from blog.models import ArticleTag

        data = super().get_api_representation(value, context)
        language = translation.get_language() or DEFAULT_LANGUAGE
        source = value.get("source") or "latest"
        count = value.get("count") or 3
        category, tag = value.get("category"), value.get("tag")
        rows = public.listed(language)
        more: str | None = "/blog"
        chosen = [page for page in value.get("articles") or [] if page is not None]
        if source == "manual":
            keys = [page.translation_key for page in chosen]
            found = {
                row.translation_key: row
                for row in public.with_card_data(rows.filter(translation_key__in=keys))
            }
            pages = [found[key] for key in dict.fromkeys(keys) if key in found][:count]
        else:
            if source == "category" and category is not None:
                rows = rows.filter(category__translation_key=category.translation_key)
                more = f"/blog/category/{category.slug}"
            elif source == "tag" and tag is not None:
                tagged = ArticleTag.objects.filter(tag__translation_key=tag.translation_key)
                rows = rows.filter(pk__in=tagged.values("page_id"))
                more = f"/blog/tag/{tag.slug}"
            pages = list(public.with_card_data(rows)[:count])
        data["category"] = category.slug if category else None
        data["tag"] = tag.slug if tag else None
        data["articles"] = [page.slug for page in chosen] if source == "manual" else []
        data["cards"] = cards(pages, language)
        data["more_href"] = more if value.get("more_link") and pages else None
        return data
