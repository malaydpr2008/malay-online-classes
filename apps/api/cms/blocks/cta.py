from wagtail import blocks

from .common import CtaBlock, ImageBlock, LibraryBlock


class CtaBannerBlock(LibraryBlock):
    """#23 CTA banner — section break with up to two buttons."""

    api_component = "CtaBannerBlock"

    variant = blocks.ChoiceBlock(
        choices=[("simple", "Simple"), ("with-image", "With image"), ("gradient", "Gradient")],
        default="simple",
    )
    title = blocks.CharBlock(max_length=120)
    body = blocks.TextBlock(required=False, default="", max_length=300)
    buttons = blocks.ListBlock(CtaBlock(optional=False), min_num=0, max_num=2)
    image = ImageBlock(
        optional=True, widths=(480, 800, 1200), help_text="Used by the with-image variant"
    )

    class Meta:
        icon = "link"
        label = "CTA banner"
