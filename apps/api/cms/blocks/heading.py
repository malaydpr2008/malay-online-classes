from wagtail import blocks

from .common import LibraryBlock


class HeadingBlock(LibraryBlock):
    """#3 Heading + intro — section starter."""

    api_component = "HeadingBlock"

    eyebrow = blocks.CharBlock(required=False, default="", max_length=80)
    title = blocks.CharBlock(max_length=120)
    subtitle = blocks.TextBlock(required=False, default="", max_length=300)
    align = blocks.ChoiceBlock(choices=[("start", "Start"), ("center", "Center")], default="start")
    level = blocks.ChoiceBlock(choices=[("h2", "Heading 2"), ("h3", "Heading 3")], default="h2")

    class Meta:
        icon = "title"
        label = "Heading + intro"
