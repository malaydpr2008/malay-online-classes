"""Partner record changes reach the website like the other site chrome (data-model.md, SC-005)."""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from cms import revalidate

from .models import PartnerInstitute


@receiver(post_save, sender=PartnerInstitute)
@receiver(post_delete, sender=PartnerInstitute)
def partner_changed(sender: Any, **kwargs: Any) -> None:
    revalidate.schedule()
