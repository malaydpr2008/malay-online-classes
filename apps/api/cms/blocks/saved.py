"""Saved-block placements (#39, slice 018a research R1, R3, R10). Filled in by US3."""

from __future__ import annotations

from typing import Any

Child = tuple[Any, Any, str | None]


def load_saved_blocks(ids: set[int]) -> dict[int, Any]:
    return {}


def resolve_placements(
    children: list[Child], context: dict[str, Any], *, refused: frozenset[str] = frozenset()
) -> list[Child]:
    return [child for child in children if child[0].name != "saved_block"]


def refuse_saved_sections(columns: Any) -> None:
    """A Section column may not place a saved block that holds a Section (research R5)."""
