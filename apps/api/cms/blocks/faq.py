from wagtail import blocks

from .common import LibraryBlock, SafeRichTextBlock


class FaqItemBlock(blocks.StructBlock):
    api_component = "FaqItem"

    question = blocks.CharBlock(max_length=200)
    answer = SafeRichTextBlock(features=["bold", "italic", "link", "ol", "ul"])


class FaqBlock(LibraryBlock):
    """#20 Accordion / FAQ — native disclosure widgets; optional FAQPage JSON-LD (FR-012)."""

    api_component = "FaqBlock"

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    items = blocks.ListBlock(FaqItemBlock(), min_num=1, max_num=30)
    faq_schema = blocks.BooleanBlock(
        required=False, default=True, help_text="Publish as FAQ structured data for search engines"
    )

    class Meta:
        icon = "help"
        label = "Accordion / FAQ"
