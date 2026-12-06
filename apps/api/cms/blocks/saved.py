"""Saved blocks #39 (slice 018a, research R1, R3, R5, R10).

A placement (`saved_block`, a snippet chooser) never reaches clients: library streams replace
it with the block its saved block holds, in the request language (live Hindi, else live
English, else nothing; previews read latest revisions). Every saved block a body uses is loaded
at once: one query, plus one more when a saved Section places saved blocks in its columns.
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import translation
from wagtail.blocks import StructBlockValidationError
from wagtail.snippets.blocks import SnippetChooserBlock

from ..paths import DEFAULT_LANGUAGE
from ..preview import preview_active
from .streams import SAVED_CONTEXT_KEY, saved_block_ids

Child = tuple[Any, Any, str | None]
# a saved Section may place saved blocks in its columns; those can't hold a Section (R5):
# two rounds of loading reach everything
LOAD_ROUNDS = 2


class SavedBlockChooserBlock(SnippetChooserBlock):
    """#39 Saved block placement: shows the chosen saved block's published version."""

    api_transparent = True  # never in the API: replaced by the block it holds (cms/schema.py)

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("label", "Saved block")
        kwargs.setdefault(
            "help_text", "Shows the saved block's published version; edit it under Saved blocks."
        )
        kwargs.setdefault("icon", "doc-empty-inverse")
        super().__init__("cms.SavedBlock", **kwargs)

    def deconstruct(self) -> tuple[str, tuple[Any, ...], dict[str, Any]]:
        # migrations store a plain snippet chooser: no class of ours to import there
        _path, _args, kwargs = super().deconstruct()
        return "wagtail.snippets.blocks.SnippetChooserBlock", ("cms.SavedBlock",), kwargs


def held(saved: Any) -> tuple[Any, Any] | None:
    """The (block, value) a saved block holds, or None."""
    content = getattr(saved, "content", None)
    if not content:
        return None
    child = content[0]
    return child.block, child.value


def _versions(ids: set[int], preview: bool, language: str) -> dict[int, Any]:
    from ..models import SavedBlock

    # One query: the chosen rows themselves (for their translation key) and their versions in the
    # reader's language and English. The revision join is only paid for in previews.
    keys = SavedBlock.objects.filter(pk__in=ids).values("translation_key")
    rows = SavedBlock.objects.filter(
        Q(pk__in=ids)
        | Q(translation_key__in=keys, locale__language_code__in={language, DEFAULT_LANGUAGE})
    ).select_related("locale", *(["latest_revision"] if preview else []))
    chosen: dict[int, Any] = {}
    by_key: dict[Any, dict[str, Any]] = {}
    for row in rows:
        if row.pk in ids:
            chosen[row.pk] = row.translation_key
        if row.locale.language_code not in {language, DEFAULT_LANGUAGE}:
            continue
        if preview and row.latest_revision_id:
            shown = row.latest_revision.as_object()
        elif row.live:
            shown = row
        else:
            continue
        by_key.setdefault(row.translation_key, {})[row.locale.language_code] = shown
    found: dict[int, Any] = {}
    for pk, key in chosen.items():
        options = by_key.get(key, {})
        version = options.get(language) or options.get(DEFAULT_LANGUAGE)
        if version is not None:
            found[pk] = version
    return found


def load_saved_blocks(ids: set[int]) -> dict[int, Any]:
    """Chosen saved block pk → the version to show in the request language (or nothing)."""
    preview = preview_active()
    language = translation.get_language() or DEFAULT_LANGUAGE
    found: dict[int, Any] = {}
    wanted = set(ids)
    for _ in range(LOAD_ROUNDS):
        wanted -= found.keys()
        if not wanted:
            break
        loaded = _versions(wanted, preview, language)
        found.update(loaded)
        wanted = {
            inner
            for version in loaded.values()
            for inner in saved_block_ids(list(version.content.raw_data))
        }
    return found


def resolve_placements(
    children: list[Child], context: dict[str, Any], *, refused: frozenset[str] = frozenset()
) -> list[Child]:
    """Swap each placement for the block its saved block holds; drop what can't be shown here."""
    saved = context.get(SAVED_CONTEXT_KEY) or {}
    resolved: list[Child] = []
    for block, value, child_id in children:
        if block.name != "saved_block":
            resolved.append((block, value, child_id))
            continue
        content = held(saved.get(getattr(value, "pk", value)))
        if content is None or content[0].name in refused:
            continue
        resolved.append((content[0], content[1], child_id))
    return resolved


def holds_section(saved: Any) -> bool:
    """Whether a saved block's current or latest version holds a Section (research R5)."""
    versions = [saved]
    if getattr(saved, "latest_revision_id", None):
        versions.append(saved.latest_revision.as_object())
    return any((content := held(v)) is not None and content[0].name == "section" for v in versions)


def refuse_saved_sections(columns: Any) -> None:
    """A Section column may not place a saved block that holds a Section (research R5)."""
    for column in columns or []:
        for child in column.get("blocks") or []:
            if child.block.name == "saved_block" and child.value and holds_section(child.value):
                message = f"“{child.value.name}” is a Section; sections can't go inside a section."
                raise StructBlockValidationError(block_errors={"columns": ValidationError(message)})
