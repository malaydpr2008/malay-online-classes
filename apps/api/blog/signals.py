"""Derived article fields (research R4, R10): reading time on every save, the ordering date once."""

from __future__ import annotations

from typing import Any

from django.db.models.signals import pre_save
from django.dispatch import receiver
from wagtail.signals import page_published

from courses.reading_time import stream_text

from .models import ArticlePage

WORDS_PER_MINUTE = {"en": 200, "hi": 150}


def reading_minutes(page: ArticlePage) -> int:
    text = " ".join([page.dek or "", stream_text(page.body)])
    words = len(text.split())
    language = page.locale.language_code if page.locale_id else "en"
    return max(1, round(words / WORDS_PER_MINUTE.get(language, 200)))


@receiver(pre_save, sender=ArticlePage)
def derive_reading_minutes(sender: Any, instance: ArticlePage, **kwargs: Any) -> None:
    instance.reading_minutes = reading_minutes(instance)


def original(page: ArticlePage) -> ArticlePage:
    """The first-created version of an article (its original language)."""
    return (
        ArticlePage.objects.filter(translation_key=page.translation_key).order_by("pk").first()
        or page
    )


@receiver(page_published, sender=ArticlePage)
def set_published_at(sender: Any, instance: ArticlePage, **kwargs: Any) -> None:
    """Both versions sort by the original's first publish; a re-publish never moves an article."""
    if instance.published_at is not None:
        return
    source = original(instance)
    when = source.published_at or source.first_published_at or instance.first_published_at
    ArticlePage.objects.filter(pk=instance.pk).update(published_at=when)
    instance.published_at = when
    if source.pk == instance.pk:  # translations published earlier follow the original's date
        ArticlePage.objects.filter(
            translation_key=instance.translation_key, published_at__isnull=False
        ).exclude(pk=instance.pk).update(published_at=when)
