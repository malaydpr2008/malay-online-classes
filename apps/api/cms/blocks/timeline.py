from wagtail import blocks

from .common import LibraryBlock

STATUS = [("done", "Done"), ("in_progress", "In progress"), ("planned", "Planned")]


class TimelineItemBlock(blocks.StructBlock):
    api_component = "TimelineItem"

    title = blocks.CharBlock(max_length=120)
    date_label = blocks.CharBlock(
        required=False, default="", max_length=40, help_text="e.g. 2024, Spring 2026"
    )
    body = blocks.TextBlock(required=False, default="", max_length=400)
    status = blocks.ChoiceBlock(choices=STATUS, default="planned")


class TimelineBlock(LibraryBlock):
    """#11 Timeline / Goals — status shown as icon + text, never colour alone."""

    api_component = "TimelineBlock"

    variant = blocks.ChoiceBlock(
        choices=[("vertical", "Vertical"), ("horizontal", "Horizontal")], default="vertical"
    )
    heading = blocks.CharBlock(required=False, default="", max_length=120)
    items = blocks.ListBlock(TimelineItemBlock(), min_num=1, max_num=20)

    class Meta:
        icon = "date"
        label = "Timeline / Goals"
