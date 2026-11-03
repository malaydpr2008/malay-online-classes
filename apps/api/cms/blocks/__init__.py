"""Block library v1 (docs/06-cms-blocks.md, contracts/blocks.md). One module per block.

Register a new block here (and in the web registry). The `type` names are part of the API contract.
"""

from wagtail import blocks

from .announcement import AnnouncementBlock
from .callout import CalloutBlock
from .columns import ColumnsBlock
from .cta import CtaBannerBlock
from .divider import DividerBlock
from .faq import FaqBlock
from .feature_grid import FeatureGridBlock
from .gallery import GalleryBlock
from .heading import HeadingBlock
from .hero import HeroBlock
from .image_text import ImageTextBlock
from .quote import QuoteBlock
from .rich_text import RichTextSectionBlock
from .stats import StatsBlock
from .testimonials import TestimonialsBlock
from .timeline import TimelineBlock
from .video import VideoBlock


class PageBodyBlock(blocks.StreamBlock):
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
    columns = ColumnsBlock()


__all__ = ["PageBodyBlock"]
