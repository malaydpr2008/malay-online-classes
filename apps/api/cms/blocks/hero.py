from wagtail import blocks

from .common import CtaBlock, ImageBlock, LibraryBlock


class HeroBlock(LibraryBlock):
    """#1 Hero — top of home and landing pages. The headline is the page's h1 and LCP element."""

    api_component = "HeroBlock"

    variant = blocks.ChoiceBlock(
        choices=[
            ("centered", "Centered"),
            ("split-image", "Split with image"),
            ("gradient-mesh", "Gradient mesh"),
        ],
        default="gradient-mesh",
    )
    eyebrow = blocks.CharBlock(required=False, default="", max_length=80)
    title = blocks.CharBlock(max_length=120)
    subtitle = blocks.TextBlock(required=False, default="", max_length=300)
    primary_cta = CtaBlock(label="Primary button")
    secondary_cta = CtaBlock(label="Secondary button")
    image = ImageBlock(optional=True, help_text="Used by the split-image variant")

    class Meta:
        icon = "pick"
        label = "Hero"
