from wagtail import blocks

from .common import ImageBlock, LibraryBlock


class FigureBlock(LibraryBlock):
    """Image with an optional caption: the "Image" of the lesson subset (docs/06-cms-blocks.md)."""

    api_component = "FigureBlock"

    image = ImageBlock()
    caption = blocks.CharBlock(required=False, default="", max_length=200)

    class Meta:
        icon = "image"
        label = "Image"
