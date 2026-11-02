from wagtail import blocks

from .common import ImageBlock, LibraryBlock


class GalleryItemBlock(blocks.StructBlock):
    api_component = "GalleryItem"

    image = ImageBlock(widths=(480, 800, 1200, 1600))
    caption = blocks.CharBlock(required=False, default="", max_length=160)


class GalleryBlock(LibraryBlock):
    """#13 Gallery — grid, masonry or lightbox (a small island, loaded only where used)."""

    api_component = "GalleryBlock"

    variant = blocks.ChoiceBlock(
        choices=[("grid", "Grid"), ("masonry", "Masonry"), ("lightbox", "Grid + lightbox")],
        default="grid",
    )
    heading = blocks.CharBlock(required=False, default="", max_length=120)
    items = blocks.ListBlock(GalleryItemBlock(), min_num=1, max_num=30)

    class Meta:
        icon = "image"
        label = "Gallery"
