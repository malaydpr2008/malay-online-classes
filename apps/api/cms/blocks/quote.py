from wagtail import blocks

from .common import ImageBlock, LibraryBlock


class QuoteBlock(LibraryBlock):
    """#15 Quote / Pull quote."""

    api_component = "QuoteBlock"

    style = blocks.ChoiceBlock(
        choices=[("quote", "Quote"), ("pull", "Pull quote")], default="quote"
    )
    text = blocks.TextBlock(max_length=600)
    author = blocks.CharBlock(required=False, default="", max_length=80)
    role = blocks.CharBlock(required=False, default="", max_length=120)
    avatar = ImageBlock(optional=True, widths=(96, 192))

    class Meta:
        icon = "openquote"
        label = "Quote"
