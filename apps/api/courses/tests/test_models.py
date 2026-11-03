"""Course structure rules (FR-004 to FR-012, data-model.md)."""

import pytest
from django.core.exceptions import ValidationError

from courses.models import ChapterPage, CoursePage, CoursesIndexPage, LessonPage, Subject
from courses.reading_time import minutes

from .factories import OUTCOMES, course, rich_text, site, words

pytestmark = pytest.mark.django_db


def test_hierarchy_is_fixed():
    assert CoursesIndexPage.parent_page_types == ["cms.HomePage"]
    assert CoursePage.parent_page_types == ["courses.CoursesIndexPage"]
    assert ChapterPage.parent_page_types == ["courses.CoursePage"]
    assert LessonPage.parent_page_types == ["courses.ChapterPage"]
    assert LessonPage.subpage_types == []


def test_courses_index_slug_must_be_courses():
    pages = site()
    pages["index"].slug = "catalog"
    with pytest.raises(ValidationError):
        pages["index"].full_clean()


def test_outcomes_four_to_eight_and_cover_alt_required():
    site()
    page = course()
    page.outcomes = OUTCOMES[:3]
    with pytest.raises(ValidationError) as error:
        page.full_clean()
    assert "outcomes" in error.value.message_dict
    page.refresh_from_db()
    page.cover_alt = " "
    with pytest.raises(ValidationError) as error:
        page.full_clean()
    assert "cover_alt" in error.value.message_dict


def test_course_slug_must_be_ascii():
    site()
    page = course()
    page.slug = "बीजगणित"
    with pytest.raises(ValidationError) as error:
        page.full_clean()
    assert "slug" in error.value.message_dict


def test_lesson_slug_unique_within_course_across_chapters():
    site()
    page = course(chapters=2, lessons=1, resource_lesson=False)
    second = LessonPage.objects.get(slug="lesson-2-1")
    second.slug = "lesson-1-1"  # used in chapter 1
    with pytest.raises(ValidationError) as error:
        second.full_clean()
    assert "slug" in error.value.message_dict
    # the same slug in another course is fine
    other = course("Geometry", "geometry", chapters=1, lessons=1, resource_lesson=False)
    lesson = LessonPage.objects.descendant_of(other).get()
    lesson.slug = "lesson-1-1"
    lesson.full_clean()
    assert page.pk != other.pk


def test_masterclass_accepts_only_video_lessons():
    site()
    page = course(format="masterclass", chapters=1, lessons=0, resource_lesson=False)
    chapter = ChapterPage.objects.child_of(page).get()
    with pytest.raises(ValidationError) as error:
        chapter.add_child(instance=LessonPage(title="Intro", slug="intro", kind="article"))
    assert "kind" in error.value.message_dict
    assert page.lesson_count == 0  # so it stays non-public (FR-010)


def test_subject_slug_not_reserved():
    site()
    subject = Subject(name="Me", slug="me", locale_id=1)
    with pytest.raises(ValidationError):
        subject.clean()


def test_article_reading_time_by_language():
    assert minutes(words(400), "en") == 2
    assert minutes(words(401), "en") == 3
    assert minutes(words(300), "hi") == 2
    assert minutes("", "en") == 1


def test_article_duration_is_computed_on_save_resource_is_entered():
    site()
    page = course(chapters=1, lessons=1, words_per_lesson=1000)
    article = LessonPage.objects.descendant_of(page).get(kind="article")
    assert article.duration_minutes == 6  # 1002 words (heading included) / 200
    resource = LessonPage.objects.descendant_of(page).get(kind="resource")
    assert resource.duration_minutes == 5
    article.body = [rich_text(f"<p>{words(200)}</p>")]
    article.save()
    assert article.duration_minutes == 1
