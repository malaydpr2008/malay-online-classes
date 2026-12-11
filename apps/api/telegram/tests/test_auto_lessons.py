"""023 US2: the day's new lessons of a course come in one post (FR-007)."""

from datetime import UTC, datetime, timedelta

import pytest
from django.utils import timezone
from django.utils.text import slugify
from wagtail.models import Page

from courses.models import ChapterPage, LessonPage
from courses.tests.factories import course, rich_text, site, translate_course
from telegram import auto, markup
from telegram.models import AutoRule, Noticed, Post

from .groups import make_chat

pytestmark = pytest.mark.django_db


@pytest.fixture
def old_course():
    """Public since three days, as its rules are."""
    make_chat()
    site()
    found = course("Maths Class 9", "maths-9", chapters=1, lessons=1, resource_lesson=False)
    auto.rules()
    AutoRule.objects.update(since=timezone.now() - timedelta(days=2))
    Page.objects.update(first_published_at=timezone.now() - timedelta(days=3))
    return found


def add(page, *titles: str) -> None:
    chapter = ChapterPage.objects.child_of(page).get()
    for title in titles:
        slug = slugify(title)
        lesson = LessonPage(title=title, slug=slug, body=[rich_text("<p>Words</p>")], live=False)
        chapter.add_child(instance=lesson)
        lesson.save_revision().publish()


def plain(post: Post) -> str:
    return markup.convert(post.body).plain


def test_one_draft_collects_them(old_course):
    auto.notice()
    assert not Post.objects.exists()
    add(old_course, "Lines")
    auto.notice()
    post = Post.objects.get()
    assert (post.source, post.source_key) == ("lessons", old_course.translation_key)
    assert plain(post) == "▶️ New lesson in Maths Class 9\n\n• Lines"
    add(old_course, "Angles & more", "Circles")
    auto.notice()
    post = Post.objects.get()
    expected = "▶️ 3 new lessons in Maths Class 9\n\n• Lines\n• Angles & more\n• Circles"
    assert plain(post) == expected
    assert post.buttons.get().url.endswith("/courses/maths-9")
    assert auto.card(post, "en") is not None


def test_after_it_was_sent_the_next_ones_wait_for_tomorrow(old_course):
    add(old_course, "Lines")
    auto.notice()
    Post.objects.update(status="sent", sent_at=timezone.now())
    add(old_course, "Angles")
    auto.notice()
    assert Post.objects.count() == 1
    assert Noticed.objects.filter(kind="lessons").count() == 1
    yesterday = timezone.now() - timedelta(days=1)
    Post.objects.update(created_at=yesterday, sent_at=yesterday)
    auto.notice()
    newest = Post.objects.order_by("-created_at")[0]
    assert Post.objects.count() == 2 and plain(newest).endswith("• Angles")


def test_many_lessons_are_shortened(old_course):
    add(old_course, *(f"Lesson number {n} {'x' * 80}" for n in range(13)))
    auto.notice()
    text = plain(Post.objects.get())
    assert "13 new lessons" in text and text.count("•") == 10 and text.endswith("and 3 more")
    assert markup.convert(Post.objects.get().body).length <= 1024


def test_a_lesson_taken_back_before_sending_is_not_named(old_course):
    add(old_course, "Lines", "Angles")
    auto.notice()
    LessonPage.objects.get(title="Lines").unpublish()
    auto.notice()
    assert plain(Post.objects.get()) == "▶️ New lesson in Maths Class 9\n\n• Angles"
    LessonPage.objects.get(title="Angles").unpublish()
    assert auto.card(Post.objects.get(), "en") is None


def test_both_languages(old_course):
    translate_course(old_course, title="गणित कक्षा 9")
    Page.objects.update(first_published_at=timezone.now() - timedelta(days=3))
    add(old_course, "Lines")
    auto.notice()
    post = Post.objects.get()
    assert "New lesson in Maths Class 9" in post.body
    assert "गणित कक्षा 9 में नया पाठ" in post.body_hi and "Lines" in post.body_hi


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2026, 12, 11, 6, 0, tzinfo=UTC), datetime(2026, 12, 11, 13, 30, tzinfo=UTC)),
        (datetime(2026, 12, 11, 14, 0, tzinfo=UTC), datetime(2026, 12, 12, 13, 30, tzinfo=UTC)),
    ],
)
def test_by_themselves_at_seven_in_the_evening(monkeypatch, now, expected):
    monkeypatch.setattr(timezone, "now", lambda: now)
    assert auto._send_at("lessons") == expected
