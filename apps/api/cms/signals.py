"""Content changes that must reach the website within 10 s (FR-017, contracts/revalidation.md)."""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from wagtail.signals import page_published, page_unpublished, post_page_move, published, unpublished

from . import revalidate
from .models import Announcement, Footer, NavigationMenu, SavedBlock, SiteSettings, Testimonial

CHROME_MODELS = (Testimonial, NavigationMenu, Footer, Announcement, SiteSettings)


@receiver(page_published)
@receiver(page_unpublished)
@receiver(post_page_move)
def page_changed(sender: Any, **kwargs: Any) -> None:
    revalidate.schedule()


@receiver(post_delete)
def page_or_snippet_deleted(sender: Any, instance: Any, **kwargs: Any) -> None:
    from wagtail.models import Page

    if isinstance(instance, (Page, SavedBlock, *CHROME_MODELS)):
        revalidate.schedule()


@receiver(post_save)
def snippet_saved(sender: Any, instance: Any, **kwargs: Any) -> None:
    if isinstance(instance, CHROME_MODELS):
        revalidate.schedule()


@receiver(published, sender=SavedBlock)
@receiver(unpublished, sender=SavedBlock)
def saved_block_changed(sender: Any, **kwargs: Any) -> None:
    """Every page placing it shows the new version (slice 018a FR-013)."""
    revalidate.schedule()
