"""Sitemap entries (slice 008 US3, FR-018/FR-019, research R8)."""

from __future__ import annotations

import pytest
from django.test import Client

from cms.models import StandardPage
from courses.public import public_lessons
from courses.tests.factories import course, ready_video, translate_course, video_lesson
from courses.tests.test_paths_api import make_path
from qa.tests.factories import answers_site, question, translate_question
from sharing import sitemap

pytestmark = pytest.mark.django_db


@pytest.fixture
def pages():
    return answers_site()


def section(name, page=None):
    params = {"page": page} if page else {}
    response = Client().get(f"/api/v1/seo/sitemap/{name}/", params)
    assert response.status_code == 200, response.content
    return {entry["path"]: entry for entry in response.json()["entries"]}


def test_courses_list_public_courses_with_their_languages(pages):
    algebra = course()
    translate_course(algebra)
    course(title="Draft", slug="draft", publish=False)
    course(title="Shapes", slug="shapes")
    entries = section("courses")
    assert set(entries) == {"/courses/algebra-basics", "/courses/shapes"}
    assert entries["/courses/algebra-basics"]["locales"] == ["en", "hi"]
    assert entries["/courses/shapes"]["locales"] == ["en"]  # a Hindi fallback is not listed
    assert entries["/courses/algebra-basics"]["lastmod"]


def test_lessons_exclude_hidden_videos_and_unpublished_lessons(pages):
    algebra = course()
    lessons = public_lessons(algebra)
    chapter = lessons[0].get_parent()
    broken = video_lesson(chapter, ready_video(stream_path=""), slug="not-playable")
    lessons[1].unpublish()
    paths = set(section("lessons"))
    assert f"/courses/algebra-basics/{lessons[0].slug}" in paths
    assert f"/courses/algebra-basics/{lessons[1].slug}" not in paths
    assert f"/courses/algebra-basics/{broken.slug}" not in paths


def test_masterclass_is_a_course_entry_not_a_lesson(pages):
    from courses.models import ChapterPage

    master = course("Thinking", "thinking", chapters=0, format="masterclass")
    chapter = ChapterPage(title="Masterclass", slug="masterclass")
    master.add_child(instance=chapter)
    chapter.save_revision().publish()
    video_lesson(chapter, ready_video(), slug="full-session")
    assert "/masterclass/thinking" in section("courses")
    assert not any(path.startswith("/masterclass") for path in section("lessons"))


def test_pages_skip_noindex_and_include_listing_routes(pages):
    about = StandardPage.objects.get(slug="about", locale__language_code="en")
    entries = section("pages")
    assert {"/", "/about", "/courses", "/paths", "/answers"} <= set(entries)
    assert entries["/"]["locales"] == ["en", "hi"]
    about.noindex = True
    about.save_revision().publish()
    assert "/about" not in section("pages")


def test_questions_paths_and_subjects(pages):
    q = question()
    translate_question(q)
    question(title="Draft question", slug="draft-q", publish=False)
    algebra = course()
    make_path([algebra])
    make_path([algebra], slug="hidden-path", live=False)
    questions = section("questions")
    assert set(questions) == {f"/answers/{q.slug}"}
    assert questions[f"/answers/{q.slug}"]["locales"] == ["en", "hi"]
    assert set(section("paths")) == {"/paths/class-10-maths"}
    assert f"/subjects/{algebra.subject.slug}" in section("subjects")


def test_index_lists_non_empty_sections_with_pages(pages):
    course()
    response = Client().get("/api/v1/seo/sitemap/")
    sections = {s["name"]: s for s in response.json()["sections"]}
    assert {"pages", "courses", "lessons", "subjects"} <= set(sections)
    assert "questions" not in sections  # no published Question yet
    assert sections["courses"]["pages"] == 1 and sections["courses"]["lastmod"]


def test_large_sections_are_paged(pages, monkeypatch):
    course()
    course(title="Shapes", slug="shapes")
    monkeypatch.setattr(sitemap, "SITEMAP_PAGE_SIZE", 1)
    assert len(section("courses", page=1)) == 1
    assert len(section("courses", page=2)) == 1
    assert Client().get("/api/v1/seo/sitemap/courses/", {"page": 3}).status_code == 404
    index = {s["name"]: s for s in Client().get("/api/v1/seo/sitemap/").json()["sections"]}
    assert index["courses"]["pages"] == 2


def test_unknown_section_is_404(pages):
    assert Client().get("/api/v1/seo/sitemap/secret/").status_code == 404


def test_query_count_does_not_grow_with_courses(pages, django_assert_max_num_queries):
    for n in range(4):
        course(title=f"Course {n}", slug=f"course-{n}", chapters=1, lessons=1)
    with django_assert_max_num_queries(30):
        section("courses")
