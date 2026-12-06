from wagtail import blocks

from .button_row import ButtonRowBlock
from .callout import CalloutBlock
from .code import CodeBlock
from .common import LibraryBlock
from .downloads import DownloadsBlock
from .figure import FigureBlock
from .heading import HeadingBlock
from .image_text import ImageTextBlock
from .math import MathBlock
from .quote import QuoteBlock
from .rich_text import RichTextSectionBlock
from .streams import LibraryStreamBlock
from .table import TableBlock
from .video import VideoBlock


class ColumnContentBlock(LibraryStreamBlock):
    """The simple blocks allowed inside a column (docs/06-cms-blocks.md #33)."""

    rich_text = RichTextSectionBlock()
    heading = HeadingBlock()
    callout = CalloutBlock()
    quote = QuoteBlock()
    video = VideoBlock()
    image_text = ImageTextBlock()
    figure = FigureBlock()
    code = CodeBlock()
    math = MathBlock()
    table = TableBlock()
    downloads = DownloadsBlock()
    button_row = ButtonRowBlock()  # slice 018a


class ColumnBlock(blocks.StructBlock):
    api_component = "Column"

    blocks = ColumnContentBlock()


class ColumnsBlock(LibraryBlock):
    """#33 Columns — 2 or 3 columns of nested simple blocks."""

    api_component = "ColumnsBlock"

    ratio = blocks.ChoiceBlock(
        choices=[
            ("1-1", "Equal (2)"),
            ("2-1", "Wide + narrow"),
            ("1-2", "Narrow + wide"),
            ("1-1-1", "Equal (3)"),
        ],
        default="1-1",
    )
    columns = blocks.ListBlock(ColumnBlock(), min_num=2, max_num=3)

    class Meta:
        icon = "grip"
        label = "Columns"
