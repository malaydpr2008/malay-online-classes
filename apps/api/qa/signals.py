"""Publishing a Question made from a suggestion marks it answered (FR-013, research R6).

Page publish/unpublish/move/delete already refresh the website through `cms.signals`.
"""

from __future__ import annotations

from typing import Any

from django.dispatch import receiver
from wagtail.signals import page_published

from . import services
from .models import QuestionPage
from .public import english_source, is_public


@receiver(page_published)
def question_published(sender: Any, instance: Any, **kwargs: Any) -> None:
    page = instance.specific
    if not isinstance(page, QuestionPage):
        return
    source = english_source(page)
    if source is not None and is_public(source):
        services.mark_answered(source)
