from wagtail import blocks

from .common import LibraryBlock


class ContinueLearningBlock(LibraryBlock):
    """#34 Continue learning: a signed-in Learner's courses in progress. Empty for everyone else;
    filled in the browser by the shell script (specs/005-learner-progress/research.md R9)."""

    api_component = "ContinueLearningBlock"

    heading = blocks.CharBlock(
        required=False,
        default="",
        help_text='Leave empty for the standard heading ("Continue learning").',
    )

    class Meta:
        icon = "history"
        label = "Continue learning"
