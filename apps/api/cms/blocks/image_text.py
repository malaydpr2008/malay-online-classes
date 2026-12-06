from wagtail import blocks

from .common import CtaBlock, ImageBlock, LibraryBlock, SafeRichTextBlock


class ImageTextBlock(LibraryBlock):
    """#12 Image + text split — storytelling; stacks on mobile."""

    api_component = "ImageTextBlock"

    image = ImageBlock(widths=(480, 800, 1200))
    image_position = blocks.ChoiceBlock(
        choices=[("left", "Left"), ("right", "Right")], default="left"
    )
    eyebrow = blocks.CharBlock(required=False, default="", max_length=80)
    title = blocks.CharBlock(max_length=120)
    body = SafeRichTextBlock(required=False, default="")
    cta = CtaBlock(label="Button", legacy_size="md")

    class Meta:
        icon = "image"
        label = "Image + text"
