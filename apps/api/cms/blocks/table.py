from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError

from .common import LibraryBlock

MAX_COLUMNS = 12
MAX_ROWS = 100


def parse_rows(text: str) -> list[list[str]]:
    """One row per line, cells separated by `|` (translators translate the text as a whole)."""
    rows = []
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        if line.strip():
            rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    width = max((len(row) for row in rows), default=0)
    return [row + [""] * (width - len(row)) for row in rows]


class TableBlock(LibraryBlock):
    """#19 Table — striped, scrolls inside its own area on small screens."""

    api_component = "TableBlock"
    api_fields = {
        "rows": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}},
    }

    caption = blocks.CharBlock(required=False, default="", max_length=200)
    header_row = blocks.BooleanBlock(
        required=False, default=True, help_text="First row is headings"
    )
    first_col_header = blocks.BooleanBlock(
        required=False, default=False, help_text="First column is headings"
    )
    striped = blocks.BooleanBlock(required=False, default=True)
    rows = blocks.TextBlock(
        help_text="One row per line; separate cells with |, e.g.  Fee | Amount",
    )

    class Meta:
        icon = "table"
        label = "Table"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        rows = parse_rows(value.get("rows") or "")
        if not rows or len(rows) > MAX_ROWS or len(rows[0]) > MAX_COLUMNS:
            raise StructBlockValidationError(
                block_errors={
                    "rows": ValidationError(
                        f"Add 1 to {MAX_ROWS} rows of at most {MAX_COLUMNS} cells."
                    )
                }
            )
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        data = super().get_api_representation(value, context)
        data["rows"] = parse_rows(value.get("rows") or "")[:MAX_ROWS]
        return data
