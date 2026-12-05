"""Library streams (slice 018a, research R1, R10).

`LibraryStreamBlock` is the base of every stream that holds library blocks. Its API representation:
- replaces saved-block placements with the block their saved block holds (`resolve_children`), loading every
  saved block a body uses in one query (the cache travels in `context`, so nested streams such as Section
  columns reuse it);
- leaves out children whose own representation is `None`: a block says "nothing to show" that way.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from wagtail import blocks

SAVED_CONTEXT_KEY = "moc_saved_blocks"

Child = tuple[blocks.Block, Any, str | None]


def saved_block_ids(raw: Any) -> Iterator[int]:
    """Every saved-block placement id in raw stream JSON, at any depth (Section columns included)."""
    if isinstance(raw, dict):
        if raw.get("type") == "saved_block" and isinstance(raw.get("value"), int):
            yield raw["value"]
        for item in raw.values():
            yield from saved_block_ids(item)
    elif isinstance(raw, list):
        for item in raw:
            yield from saved_block_ids(item)


class LibraryStreamBlock(blocks.StreamBlock):
    # child names whose placements this stream may not show (e.g. a saved Section inside a Section column)
    refused_saved_types: frozenset[str] = frozenset()

    def get_api_representation(self, value: Any, context: Any = None) -> list[dict[str, Any]]:
        if value is None:
            return []
        context = self._with_saved_cache(value, context)
        children: list[Child] = [(child.block, child.value, child.id) for child in value]
        representation = []
        for block, child_value, child_id in self.resolve_children(children, context):
            rep = block.get_api_representation(child_value, context=context)
            if rep is None:
                continue
            representation.append({"type": block.name, "value": rep, "id": child_id})
        return representation

    def resolve_children(self, children: list[Child], context: dict[str, Any]) -> list[Child]:
        from .saved import resolve_placements

        return resolve_placements(children, context, refused=self.refused_saved_types)

    @staticmethod
    def _with_saved_cache(value: Any, context: Any) -> dict[str, Any]:
        context = dict(context or {})
        if SAVED_CONTEXT_KEY not in context:
            from .saved import load_saved_blocks

            raw = value.raw_data if hasattr(value, "raw_data") else value
            context[SAVED_CONTEXT_KEY] = load_saved_blocks(set(saved_block_ids(list(raw))))
        return context
