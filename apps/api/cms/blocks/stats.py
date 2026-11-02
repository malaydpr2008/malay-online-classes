from wagtail import blocks

from .common import LibraryBlock


class StatItemBlock(blocks.StructBlock):
    api_component = "StatItem"

    value = blocks.IntegerBlock(min_value=0, max_value=10_000_000)
    prefix = blocks.CharBlock(required=False, default="", max_length=4)
    suffix = blocks.CharBlock(required=False, default="", max_length=6, help_text="e.g. %, +, K")
    label = blocks.CharBlock(max_length=60)


class StatsBlock(LibraryBlock):
    """#5 Stats counter — trust strip (count-up animation, none under reduced motion)."""

    api_component = "StatsBlock"

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    items = blocks.ListBlock(StatItemBlock(), min_num=2, max_num=4)

    class Meta:
        icon = "order"
        label = "Stats counter"
