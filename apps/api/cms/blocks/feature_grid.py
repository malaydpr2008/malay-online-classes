from wagtail import blocks

from .common import ImageBlock, LibraryBlock, LinkBlock, card_style_block

# Curated Lucide icons (the web maps each name to its component; keep both lists in sync).
FEATURE_ICONS = [
    "award", "book-open", "calculator", "circle-check", "clock", "globe", "graduation-cap",
    "heart-handshake", "languages", "laptop", "layout-list", "lightbulb", "map-pin",
    "message-circle", "pencil", "phone", "rocket", "shield-check", "sparkles", "star", "target",
    "trophy", "users", "video",
]  # fmt: skip


class FeatureItemBlock(blocks.StructBlock):
    api_component = "FeatureItem"

    icon = blocks.ChoiceBlock(choices=[(name, name) for name in FEATURE_ICONS], required=False)
    image = ImageBlock(optional=True, widths=(480, 800))
    title = blocks.CharBlock(max_length=80)
    body = blocks.TextBlock(required=False, default="", max_length=300)
    link = LinkBlock()


class FeatureGridBlock(LibraryBlock):
    """#4 Feature grid — why us, benefits."""

    api_component = "FeatureGridBlock"

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    heading_level = blocks.ChoiceBlock(
        choices=[("h2", "Heading 2"), ("h3", "Heading 3 (a group inside a section)")],
        default="h2",
        help_text="Cards are one level below the heading",
    )
    columns = blocks.ChoiceBlock(choices=[("2", "2"), ("3", "3"), ("4", "4")], default="3")
    style = blocks.ChoiceBlock(
        choices=[("icon", "Icon"), ("image", "Image"), ("numbered", "Numbered")], default="icon"
    )
    items = blocks.ListBlock(FeatureItemBlock(), min_num=1, max_num=12)

    card_style = card_style_block()

    class Meta:
        icon = "table"
        label = "Feature grid"
