"""Block library v1 (docs/06-cms-blocks.md, contracts/blocks.md). One module per block.

Register a new block here (and in the web registry). The `type` names are part of the API contract.
"""

from wagtail import blocks

from .announcement import AnnouncementBlock
from .article_list import ArticleListBlock
from .button_row import ButtonRowBlock
from .callout import CalloutBlock
from .code import CodeBlock
from .columns import ColumnsBlock
from .contact_map import ContactMapBlock
from .continue_learning import ContinueLearningBlock
from .course_listing import CourseCarouselBlock, PathShowcaseBlock
from .cta import CtaBannerBlock
from .divider import DividerBlock
from .downloads import DownloadsBlock
from .faq import FaqBlock
from .feature_grid import FeatureGridBlock
from .figure import FigureBlock
from .gallery import GalleryBlock
from .goal_progress import GoalProgressBlock
from .heading import HeadingBlock
from .hero import HeroBlock
from .image_text import ImageTextBlock
from .institute_gallery import InstituteGalleryBlock
from .instructor_spotlight import InstructorSpotlightBlock
from .logo_strip import LogoStripBlock
from .math import MathBlock
from .qa_highlights import QaHighlightsBlock
from .quote import QuoteBlock
from .rich_text import RichTextSectionBlock
from .saved import SavedBlockChooserBlock
from .section import section_block
from .stats import StatsBlock
from .streams import LibraryStreamBlock
from .supporters_wall import SupportersWallBlock
from .table import TableBlock
from .tabs import TabsBlock
from .testimonials import TestimonialsBlock
from .timeline import TimelineBlock
from .upi_donation import UpiDonationBlock
from .video import VideoBlock


class PageBodyBlock(LibraryStreamBlock):
    hero = HeroBlock()
    rich_text = RichTextSectionBlock()
    heading = HeadingBlock()
    feature_grid = FeatureGridBlock()
    stats = StatsBlock()
    testimonials = TestimonialsBlock()
    timeline = TimelineBlock()
    image_text = ImageTextBlock()
    gallery = GalleryBlock()
    video = VideoBlock()
    quote = QuoteBlock()
    callout = CalloutBlock()
    faq = FaqBlock()
    cta_banner = CtaBannerBlock()
    announcement = AnnouncementBlock()
    divider = DividerBlock()
    continue_learning = ContinueLearningBlock()
    columns = ColumnsBlock()
    # slice 003 (contracts/blocks.md)
    figure = FigureBlock()
    code = CodeBlock()
    math = MathBlock()
    table = TableBlock()
    tabs = TabsBlock()
    downloads = DownloadsBlock()
    course_carousel = CourseCarouselBlock()
    path_showcase = PathShowcaseBlock()
    qa_highlights = QaHighlightsBlock()
    # slice 009
    upi_donation = UpiDonationBlock()
    goal_progress = GoalProgressBlock()
    instructor_spotlight = InstructorSpotlightBlock()
    logo_strip = LogoStripBlock()
    supporters_wall = SupportersWallBlock()
    # slice 017
    contact_map = ContactMapBlock()
    institute_gallery = InstituteGalleryBlock()
    # slice 018
    article_list = ArticleListBlock()
    # slice 018a (section: added below, its columns hold this set)
    button_row = ButtonRowBlock()
    saved_block = SavedBlockChooserBlock()


class LessonBodyBlock(LibraryStreamBlock):
    """The lesson-only subset (docs/06-cms-blocks.md, FR-026): consistent, printable lessons."""

    rich_text = RichTextSectionBlock()
    callout = CalloutBlock()
    code = CodeBlock()
    math = MathBlock()
    table = TableBlock()
    tabs = TabsBlock()
    figure = FigureBlock()
    video = VideoBlock()
    quote = QuoteBlock()
    downloads = DownloadsBlock()
    faq = FaqBlock()


class CourseAboutBlock(LessonBodyBlock):
    """A course's long description: the lesson subset plus section headings."""

    heading = HeadingBlock()


class ArticleBodyBlock(LessonBodyBlock):
    """A blog article: the lesson subset plus layout and promotion blocks (slice 018,
    contracts/blocks.md). Page-level blocks (hero, announcement, institute, donate) stay out."""

    heading = HeadingBlock()
    image_text = ImageTextBlock()
    gallery = GalleryBlock()
    columns = ColumnsBlock()
    divider = DividerBlock()
    cta_banner = CtaBannerBlock()
    course_carousel = CourseCarouselBlock()
    article_list = ArticleListBlock()
    upi_donation = UpiDonationBlock()
    button_row = ButtonRowBlock()
    saved_block = SavedBlockChooserBlock()


# ── Slice 018a: layout tools (research R5, R11) ───────────────────────────────────────────

PAGE_LEVEL = frozenset({"hero", "announcement", "continue_learning"})


def _stream(
    name: str,
    base: type[blocks.StreamBlock],
    *,
    exclude: frozenset[str],
    refused: frozenset[str] = frozenset(),
) -> type[LibraryStreamBlock]:
    """`base`'s children minus `exclude` (instances shared, as Wagtail's subclasses do)."""
    children = {
        child_name: child
        for child_name, child in base.base_blocks.items()
        if child_name not in exclude
    }
    attrs = {**children, "refused_saved_types": refused, "__module__": __name__}
    return type(name, (LibraryStreamBlock,), attrs)


# what a Section column may hold: the page set minus page-level blocks, Section itself and Columns;
# a placed saved block that holds a Section is left out there (research R5)
NO_SECTION = frozenset({"section"})
SectionContentBlock = _stream(
    "SectionContentBlock",
    PageBodyBlock,
    exclude=PAGE_LEVEL | {"section", "columns"},
    refused=NO_SECTION,
)
ArticleSectionContentBlock = _stream(
    "ArticleSectionContentBlock",
    ArticleBodyBlock,
    exclude=frozenset({"section", "columns"}),
    refused=NO_SECTION,
)
PageBodyBlock.base_blocks["section"] = section_block(
    SectionContentBlock(required=False), component="SectionBlock", column_component="SectionColumn"
)
PageBodyBlock.base_blocks["section"].set_name("section")
ArticleBodyBlock.base_blocks["section"] = section_block(
    ArticleSectionContentBlock(required=False),
    component="ArticleSectionBlock",
    column_component="ArticleSectionColumn",
)
ArticleBodyBlock.base_blocks["section"].set_name("section")

# what a saved block may hold (#39): one page block, never a page-level one or another placement
SavedContentBlock = _stream(
    "SavedContentBlock", PageBodyBlock, exclude=PAGE_LEVEL | {"saved_block"}
)


# stream class → OpenAPI component name (cms/schema.py)
BODY_COMPONENTS = {
    "PageBodyBlock": PageBodyBlock,
    "LessonBodyBlock": LessonBodyBlock,
    "CourseAboutBlock": CourseAboutBlock,
    "ArticleBodyBlock": ArticleBodyBlock,
}

__all__ = [
    "BODY_COMPONENTS",
    "ArticleBodyBlock",
    "CourseAboutBlock",
    "LessonBodyBlock",
    "PageBodyBlock",
    "SavedContentBlock",
]
