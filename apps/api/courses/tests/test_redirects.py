"""Old URLs redirect after renames and moves (US6, FR-028, SC-007, research R11)."""

import pytest
from django.test import Client
from wagtail.contrib.redirects.models import Redirect
from wagtail.models import Locale

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from cms.models import StandardPage
from courses.models import ChapterPage, CoursePage, LearningPath, LessonPage, PathItem

from .factories import course, site, subject

pytestmark = pytest.mark.django_db


def resolve(path):
    response = Client().get("/api/v1/redirects/resolve/", {"path": path})
    return response.json()["to"] if response.status_code == 200 else None


def rename(page, slug):
    page.slug = slug
    page.save_revision().publish()


def test_lesson_rename_redirects_old_url():
    site()
    course(chapters=1, lessons=2, resource_lesson=False)
    rename(LessonPage.objects.get(slug="lesson-1-1"), "intro")
    assert resolve("/courses/algebra-basics/lesson-1-1") == "/courses/algebra-basics/intro"
    assert resolve("/courses/algebra-basics/lesson-1-2") is None  # unchanged lessons need none


def test_course_rename_redirects_course_and_every_lesson():
    site()
    page = course(chapters=2, lessons=1, resource_lesson=False)
    rename(page, "algebra")
    assert resolve("/courses/algebra-basics") == "/courses/algebra"
    assert resolve("/courses/algebra-basics/lesson-2-1") == "/courses/algebra/lesson-2-1"


def test_chain_resolves_in_one_hop_without_loops():
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False)
    rename(page, "b")
    page.refresh_from_db()
    rename(page, "c")
    assert resolve("/courses/algebra-basics") == "/courses/c"
    assert resolve("/courses/b") == "/courses/c"
    page.refresh_from_db()
    rename(page, "algebra-basics")  # back to A: the live page wins, no loop
    assert resolve("/courses/algebra-basics") is None
    assert resolve("/courses/c") == "/courses/algebra-basics"


def test_moving_a_lesson_between_chapters_keeps_its_url():
    site()
    page = course(chapters=2, lessons=1, resource_lesson=False)
    lesson = LessonPage.objects.get(slug="lesson-1-1")
    lesson.move(ChapterPage.objects.child_of(page).get(slug="chapter-2"), pos="last-child")
    assert not Redirect.objects.exists()  # chapters are not part of the URL


def test_moving_a_lesson_to_another_course_redirects():
    site()
    course(chapters=1, lessons=1, resource_lesson=False)
    other = course("Geometry", "geometry", chapters=1, lessons=1, resource_lesson=False)
    lesson = LessonPage.objects.get(
        slug="lesson-1-1", path__startswith=CoursePage.objects.get(slug="algebra-basics").path
    )
    lesson.slug = "moved-lesson"
    lesson.save()
    lesson.move(ChapterPage.objects.child_of(other).get(), pos="last-child")
    assert resolve("/courses/algebra-basics/moved-lesson") == "/courses/geometry/moved-lesson"


def test_new_live_page_at_the_old_path_removes_the_stale_redirect():
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False)
    rename(page, "algebra")
    assert Redirect.objects.filter(old_path="/courses/algebra-basics").exists()
    course("New algebra", "algebra-basics", chapters=1, lessons=1, resource_lesson=False)
    assert not Redirect.objects.filter(old_path="/courses/algebra-basics").exists()


def test_redirect_to_an_unpublished_course_is_404():
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False)
    rename(page, "algebra")
    CoursePage.objects.get(slug="algebra").unpublish()
    assert resolve("/courses/algebra-basics") is None


def test_cms_page_rename_redirects():
    pages = site()
    about = StandardPage.objects.get(pk=pages["about"].pk)
    rename(about, "about-us")
    assert resolve("/about") == "/about-us"


def test_subject_and_path_slug_changes():
    site()
    maths = subject()
    maths.slug = "maths"
    maths.save()
    assert resolve("/subjects/mathematics") == "/subjects/maths"
    maths.slug = "math"
    maths.save()
    assert resolve("/subjects/mathematics") == "/subjects/math"  # chain flattened
    assert resolve("/subjects/maths") == "/subjects/math"
    en = Locale.objects.get(language_code="en")
    path = LearningPath(title="P", slug="start", locale=en)
    path.items = [PathItem(course=course(chapters=1, lessons=1), locale=en)]
    path.save()
    path.slug = "begin"
    path.save()
    assert resolve("/paths/start") == "/paths/begin"


def test_unknown_path_is_404_and_only_admins_edit_redirects():
    assert resolve("/nope") is None
    admin = make_user("admin@x.com", role=roles.ADMIN)[0]
    editor = make_user("editor@x.com", role=roles.CONTENT_EDITOR)[0]
    assert admin.has_perm("wagtailredirects.change_redirect")
    assert not editor.has_perm("wagtailredirects.add_redirect")
