from wagtail import blocks

from .common import LibraryBlock


class MathBlock(LibraryBlock):
    """#18 Math — a display formula in LaTeX, typeset as MathML on the web server (research R12).

    Inline formulas go in rich text between \\( and \\), e.g. \\(x^2 + 1\\).
    """

    api_component = "MathBlock"

    latex = blocks.TextBlock(help_text="LaTeX, e.g. x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}")
    caption = blocks.CharBlock(required=False, default="", max_length=200)

    class Meta:
        icon = "plus-inverse"
        label = "Math formula"
