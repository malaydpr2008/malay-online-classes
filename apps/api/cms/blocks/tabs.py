from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError

from .callout import CalloutBlock
from .code import CodeBlock
from .common import LibraryBlock
from .downloads import DownloadsBlock
from .figure import FigureBlock
from .help import apply_picker_help
from .math import MathBlock
from .quote import QuoteBlock
from .rich_text import RichTextSectionBlock
from .table import TableBlock


class TabContentBlock(blocks.StreamBlock):
    """Simple blocks allowed inside a tab (no tabs in tabs)."""

    rich_text = RichTextSectionBlock()
    callout = CalloutBlock()
    code = CodeBlock()
    math = MathBlock()
    table = TableBlock()
    figure = FigureBlock()
    quote = QuoteBlock()
    downloads = DownloadsBlock()

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        apply_picker_help(self)  # 018b: a sentence and a picture in the block picker


class TabBlock(blocks.StructBlock):
    api_component = "Tab"

    title = blocks.CharBlock(max_length=60)
    blocks = TabContentBlock()


class TabsBlock(LibraryBlock):
    """#21 Tabs — 2 to 6 tabs of simple blocks; ARIA tabs via an inline script (research R10)."""

    api_component = "TabsBlock"

    tabs = blocks.ListBlock(TabBlock(), min_num=2, max_num=6)

    class Meta:
        icon = "folder-open-1"
        label = "Tabs"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        titles = [(tab.get("title") or "").strip().lower() for tab in value.get("tabs") or []]
        if len(set(titles)) != len(titles):
            raise StructBlockValidationError(
                block_errors={"tabs": ValidationError("Give each tab a different title.")}
            )
        return value
