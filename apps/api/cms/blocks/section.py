"""#38 Section: a themed band holding a grid of nested blocks in set layouts.

Slice 018a, contracts/blocks.md. The column streams are built in `cms/blocks/__init__.py` from the
page and article sets (research R5); `section_block()` makes the page and article variants.
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError

from .common import ImageBlock, LibraryBlock

LAYOUTS = [
    ("1", "One column"),
    ("1-1", "Two halves (½ + ½)"),
    ("2-1", "Two-thirds + one-third (⅔ + ⅓)"),
    ("1-2", "One-third + two-thirds (⅓ + ⅔)"),
    ("1-1-1", "Three thirds (⅓ × 3)"),  # noqa: RUF001
    ("1-1-1-1", "Four quarters (¼ × 4)"),  # noqa: RUF001
]
COLUMN_COUNT = {key: len(key.split("-")) for key, _label in LAYOUTS}


class SectionHeadingBlock(blocks.StructBlock):
    """Optional heading above the grid; `null` in the API when every field is empty."""

    api_component = "SectionHeading"
    optional = True

    eyebrow = blocks.CharBlock(required=False, default="", max_length=80)
    title = blocks.CharBlock(
        required=False,
        default="",
        max_length=120,
        help_text="Shown as a level-2 heading. Inside this section, give grids a level-3 heading.",
    )
    subtitle = blocks.TextBlock(required=False, default="", max_length=300)
    align = blocks.ChoiceBlock(choices=[("start", "Start"), ("center", "Center")], default="start")

    class Meta:
        label = "Heading (optional)"
        collapsed = True

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any] | None:
        if not any((value.get(name) or "").strip() for name in ("eyebrow", "title", "subtitle")):
            return None
        return super().get_api_representation(value, context)


class SectionBlock(LibraryBlock):
    """#38 Section: a themed band (any theme, optional photo) with 1 to 4 columns of blocks."""

    api_component = "SectionBlock"
    column_component = "SectionColumn"

    heading = SectionHeadingBlock()
    layout = blocks.ChoiceBlock(
        choices=LAYOUTS,
        default="1-1",
        help_text="Columns sit side by side on wide screens and stack, in order, on phones.",
    )
    align = blocks.ChoiceBlock(
        choices=[("start", "Top"), ("center", "Centre"), ("end", "Bottom")],
        default="start",
        label="Vertical alignment",
    )
    background = ImageBlock(
        optional=True,
        widths=(800, 1200, 1600, 2400),
        label="Background photo (optional)",
        help_text="Covered by the theme's colour so text stays readable",
    )

    class Meta:
        icon = "doc-full"
        label = "Section (band with columns)"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        count = COLUMN_COUNT.get(value.get("layout") or "1-1", 2)
        columns = value.get("columns") or []
        if len(columns) > count:
            raise StructBlockValidationError(
                block_errors={
                    "columns": ValidationError(
                        _("This layout has %(count)s column(s): remove the extra column areas.")
                        % {"count": count}
                    )
                }
            )
        from .saved import refuse_saved_sections

        refuse_saved_sections(columns)
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any] | None:
        rep = super().get_api_representation(value, context)
        count = COLUMN_COUNT.get(rep.get("layout") or "1-1", 2)
        columns = list(rep.get("columns") or [])[:count]
        columns += [{"blocks": []} for _i in range(count - len(columns))]
        if not any(column["blocks"] for column in columns):
            return None  # nothing to show: no empty band (FR-007)
        rep["columns"] = columns
        return rep


def section_block(
    content: blocks.StreamBlock, *, component: str, column_component: str
) -> SectionBlock:
    """A Section whose columns hold `content` (page set or article set, research R5, R11)."""

    class Column(blocks.StructBlock):
        api_component = column_component

        def __init__(self, **kwargs: Any) -> None:
            super().__init__([("blocks", content)], **kwargs)

        class Meta:
            label = "Column"

    class Section(SectionBlock):
        api_component = component

        def __init__(self, **kwargs: Any) -> None:
            super().__init__(
                [
                    (
                        "columns",
                        blocks.ListBlock(
                            Column(),
                            min_num=1,
                            max_num=4,
                            help_text="One area per column of the layout",
                        ),
                    )
                ],
                **kwargs,
            )
            # keep the shared options last in the editor (LibraryBlock), after columns
            self.child_blocks["options"] = self.child_blocks.pop("options")

    Section.__name__ = Section.__qualname__ = component
    Column.__name__ = Column.__qualname__ = column_component
    return Section()
