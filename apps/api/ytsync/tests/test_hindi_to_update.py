"""Slice 018c US3 (clarification 2): an English lesson changed by the YouTube sync does not put its
Hindi version on "Hindi to update"; only English changes published by a person do."""

import pytest
from django.contrib.auth import get_user_model
from wagtail.models import Locale

from courses.models import LessonPage
from workspace import hindi

from .factories import make_link, publish, run

pytestmark = pytest.mark.django_db


def test_a_youtube_title_change_is_not_listed(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    lesson = publish(LessonPage.objects.get(video__youtube_id="mocvid00001"))
    translation = lesson.copy_for_translation(
        Locale.objects.get(language_code="hi"), copy_parents=True
    ).specific
    translation.title = "सीधी रेखा में गति"
    translation.save_revision().publish()
    admin = get_user_model().objects.create_superuser("yt-hindi@x.com", "pw-yt-hindi-2026")
    assert hindi.count(admin) == 0
    run(link, "v2")  # YouTube renamed the video: the live English lesson changes
    assert LessonPage.objects.get(pk=lesson.pk).title.endswith("(updated)")
    assert hindi.count(admin) == 0
