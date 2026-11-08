"""Which videos may be played through /embed/video/{token} (004 research R7).

Only playable assets that published content refers to: a live video lesson, a live course's trailer,
a live Question's answer (slice 007/008), or a Video embed block on a live page (Wagtail's
ReferenceIndex).
"""

from __future__ import annotations

from django.contrib.contenttypes.models import ContentType
from wagtail.models import Page, ReferenceIndex

from .models import VideoAsset


def embeddable(asset: VideoAsset) -> bool:
    if not asset.is_playable:
        return False
    from courses.models import CoursePage, LessonPage

    if LessonPage.objects.live().filter(video=asset).exists():
        return True
    if CoursePage.objects.live().filter(trailer=asset).exists():
        return True
    from qa.models import QuestionPage

    if QuestionPage.objects.live().filter(video=asset).exists():
        return True
    references = ReferenceIndex.get_references_to(asset)
    page_types = {ct.pk for ct in ContentType.objects.get_for_models(Page).values()}
    page_ids = [
        int(ref.object_id)
        for ref in references
        if ref.base_content_type_id in page_types or ref.content_type_id in page_types
    ]
    return Page.objects.live().filter(pk__in=page_ids).exists()
