"""Block library v1 (docs/06-cms-blocks.md, contracts/blocks.md). One module per block.

Register a new block here (and in the web registry). The `type` names are part of the API contract.
"""

from wagtail import blocks

from .cta import CtaBannerBlock
from .faq import FaqBlock
from .feature_grid import FeatureGridBlock
from .heading import HeadingBlock
from .hero import HeroBlock
from .rich_text import RichTextSectionBlock
from .stats import StatsBlock


class PageBodyBlock(blocks.StreamBlock):
    hero = HeroBlock()
    rich_text = RichTextSectionBlock()
    heading = HeadingBlock()
    feature_grid = FeatureGridBlock()
    stats = StatsBlock()
    cta_banner = CtaBannerBlock()
    faq = FaqBlock()


__all__ = ["PageBodyBlock"]
