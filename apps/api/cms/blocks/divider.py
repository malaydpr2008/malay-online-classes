from wagtail import blocks

from .common import LibraryBlock


class DividerBlock(LibraryBlock):
    """#32 Divider / spacer."""

    api_component = "DividerBlock"

    style = blocks.ChoiceBlock(
        choices=[("line", "Line"), ("dots", "Dots"), ("wave", "Wave"), ("space", "Space only")],
        default="line",
    )

    class Meta:
        icon = "horizontalrule"
        label = "Divider / spacer"
