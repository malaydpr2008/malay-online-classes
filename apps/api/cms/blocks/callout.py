from wagtail import blocks

from .common import LibraryBlock, SafeRichTextBlock


class CalloutBlock(LibraryBlock):
    """#16 Callout — note, tip, warning, important, exam tip."""

    api_component = "CalloutBlock"

    kind = blocks.ChoiceBlock(
        choices=[
            ("note", "Note"),
            ("tip", "Tip"),
            ("warning", "Warning"),
            ("important", "Important"),
            ("exam-tip", "Exam tip"),
        ],
        default="note",
    )
    title = blocks.CharBlock(required=False, default="", max_length=120)
    body = SafeRichTextBlock(features=["bold", "italic", "link", "ol", "ul"])

    class Meta:
        icon = "warning"
        label = "Callout"
