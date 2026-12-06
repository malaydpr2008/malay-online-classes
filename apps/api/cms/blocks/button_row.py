from typing import Any

from wagtail import blocks

from .common import CtaBlock, LibraryBlock


class ButtonRowBlock(LibraryBlock):
    """#40 Button row: one to three buttons on their own (slice 018a, FR-019)."""

    api_component = "ButtonRowBlock"

    buttons = blocks.ListBlock(CtaBlock(optional=False), min_num=1, max_num=3)
    align = blocks.ChoiceBlock(
        choices=[("start", "Start"), ("center", "Centre"), ("end", "End")], default="start"
    )

    class Meta:
        icon = "link"
        label = "Button row"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any] | None:
        rep = super().get_api_representation(value, context)
        rep["buttons"] = [button for button in rep["buttons"] if button]
        return rep if rep["buttons"] else None  # buttons whose pages aren't live are left out
