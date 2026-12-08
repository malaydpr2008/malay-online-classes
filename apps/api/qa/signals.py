"""Publishing a Question made from a suggestion marks it answered (FR-013, research R6).

Page publish/unpublish/move/delete already refresh the website through `cms.signals`.
"""

from __future__ import annotations

from typing import Any

from django.dispatch import receiver
from wagtail.signals import page_published

from . import services
from .models import QuestionPage
from .public import public_lead


@receiver(page_published)
def question_published(sender: Any, instance: Any, **kwargs: Any) -> None:
    page = instance.specific
    if not isinstance(page, QuestionPage):
        return
    public = public_lead(page)  # slice 018d: any version may be the public one
    if public is not None:
        services.mark_answered(public)
