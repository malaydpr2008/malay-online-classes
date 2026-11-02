from .common import LibraryBlock, SafeRichTextBlock


class RichTextSectionBlock(LibraryBlock):
    """#2 Rich text — prose with headings, lists and links."""

    api_component = "RichTextBlock"

    body = SafeRichTextBlock()

    class Meta:
        icon = "doc-full"
        label = "Rich text"
