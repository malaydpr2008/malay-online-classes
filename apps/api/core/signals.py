"""A published page whose address another item already uses (slice 018d research R6).

The admin form refuses a clashing slug when it is saved; a workflow approval or a scheduled publish
can still publish a page saved before the other item existed. That is logged for staff (page id and
type only, never content) and never stops the publish: at read time the English item keeps the
address (`core.addresses.resolve`).
"""

from __future__ import annotations

import logging
from typing import Any

from wagtail.signals import page_published

from .addresses import clash

logger = logging.getLogger(__name__)


def check_address(sender: Any, instance: Any, **kwargs: Any) -> None:
    try:
        other = clash(instance.slug, instance.get_parent(), instance)
    except Exception:  # never break a publish over this check
        logger.exception("address check failed for page %s", instance.pk)
        return
    if other is not None:
        logger.error(
            "published page %s (%s) shares its address with page %s",
            instance.pk,
            instance._meta.label,
            other.pk,
        )


page_published.connect(check_address, dispatch_uid="core.address_clash")
