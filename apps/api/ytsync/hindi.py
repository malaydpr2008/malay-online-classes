"""Hindi prefill from YouTube's own translations, once per lesson (R11, clarification Q2).

Only when the English lesson has no Hindi version and its chapter has one: the lesson is copied
into Hindi (as `cms.site_setup.ensure_translation` does for seeds) with YouTube's Hindi title and
description, saved as a draft and never published. Once a Hindi version exists, YouTube's Hindi
is never used again: the website owns Hindi.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from wagtail.log_actions import log
from wagtail.models import Locale

from courses.models import ChapterPage, LessonPage

from .models import ItemState
from .writer import SOURCE, short_title

if TYPE_CHECKING:
    from .models import PlaylistLink
    from .sync import Fetched

HINDI = "hi"


def prefill(link: PlaylistLink, fetched: Fetched) -> int:
    locale = Locale.objects.filter(language_code=HINDI).first()
    if locale is None:
        return 0
    created = 0
    items = link.items.filter(state=ItemState.PRESENT, hi_prefilled=False, lesson__isnull=False)
    for item in items.select_related("lesson"):
        state = fetched.states.get(item.youtube_id)
        if state is None or not state.hi_title or item.lesson is None:
            continue
        lesson = LessonPage.objects.get(pk=item.lesson_id)
        if lesson.get_translation_or_none(locale) is not None:
            item.hi_prefilled = True  # the website already has Hindi: never touch it
            item.save(update_fields=["hi_prefilled"])
            continue
        chapter = lesson.get_parent().specific
        if not isinstance(chapter, ChapterPage) or chapter.get_translation_or_none(locale) is None:
            continue  # retried at the next sync (costs no units)
        hindi = lesson.copy_for_translation(locale, copy_parents=False).specific
        hindi.title = short_title(state.hi_title)
        hindi.draft_title = hindi.title
        hindi.about_video = state.hi_description
        hindi.save(update_fields=["title", "draft_title", "about_video"])
        hindi.save_revision(log_action=False, clean=False)
        log(instance=hindi, action="ytsync.create", user=None, data={**SOURCE, "language": HINDI})
        item.hi_prefilled = True
        item.save(update_fields=["hi_prefilled"])
        created += 1
    return created
