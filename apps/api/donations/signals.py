"""The supporters wall follows the Admin within seconds (FR-019, research R10).

Only a change in what the wall shows refreshes the website: approving, removing, deleting an
on-wall report, or editing one that is on the wall. New reports never do (they wait for review).
"""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from cms import revalidate

from .models import DonationIntent


def _shown(intent: DonationIntent) -> tuple[str, str] | None:
    return (intent.name, intent.message) if intent.on_wall else None


@receiver(pre_save, sender=DonationIntent)
def remember_wall_state(sender: Any, instance: DonationIntent, **kwargs: Any) -> None:
    before = DonationIntent.objects.filter(pk=instance.pk).first() if instance.pk else None
    instance._wall_before = _shown(before) if before else None  # type: ignore[attr-defined]


@receiver(post_save, sender=DonationIntent)
def wall_changed(sender: Any, instance: DonationIntent, **kwargs: Any) -> None:
    if getattr(instance, "_wall_before", None) != _shown(instance):
        revalidate.schedule()


@receiver(post_delete, sender=DonationIntent)
def wall_row_deleted(sender: Any, instance: DonationIntent, **kwargs: Any) -> None:
    if instance.on_wall:
        revalidate.schedule()
