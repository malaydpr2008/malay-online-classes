"""seed_courses (FR-032): demo content in English and Hindi, idempotent."""

import pytest
from django.core.management import call_command
from django.test import Client

from courses.models import CoursePage, LearningPath, LessonPage, PathItem, Subject

pytestmark = pytest.mark.django_db


def counts():
    return (
        Subject.objects.count(),
        CoursePage.objects.count(),
        LessonPage.objects.count(),
        LearningPath.objects.count(),
        PathItem.objects.count(),
    )


def test_seed_is_idempotent_and_bilingual():
    call_command("seed_cms")
    call_command("seed_courses")
    first = counts()
    call_command("seed_courses")
    assert counts() == first
    assert first == (4, 4, 20, 2, 4)  # en + hi of: 2 subjects, 2 courses, 10 lessons, 1 path
    algebra = Client().get("/api/v1/courses/algebra-basics/", {"locale": "hi"}).json()
    assert algebra["title"] == "बीजगणित की बुनियाद" and algebra["fallback"] is False
    assert len(algebra["chapters"]) == 3
    assert algebra["subject"]["name"] == "गणित"
    assert algebra["paths"][0]["slug"] == "first-steps"
    lesson = Client().get("/api/v1/courses/algebra-basics/lessons/two-step-equations/").json()
    assert lesson["lesson"]["toc"][1]["text"] == "Check your answer"
    hi_path = LearningPath.objects.get(locale__language_code="hi")
    assert hi_path.live
    assert list(hi_path.items.order_by("sort_order").values_list("note", flat=True)) == [
        "यहाँ से शुरू करें",
        "बीजगणित की बुनियाद के बाद करें",
    ]


@pytest.mark.parametrize("locale", ["en", "hi"])
def test_hindi_only_samples_seed_twice_and_open_in_both_languages(locale, settings):
    """slice 018d: `seed_courses --hindi-only` (the CI stack runs it) and `seed_qa --hindi-only`."""
    from courses.tests.factories import ready_video

    settings.CMS_REVALIDATE_SECRET = ""
    call_command("seed_cms", verbosity=0)
    ready_video()
    for _ in range(2):
        call_command("seed_courses", "--hindi-only", verbosity=0)
        call_command("seed_qa", "--hindi-only", verbosity=0)
    client = Client()
    for url in ("/api/v1/courses/hindi-sample-course/", "/api/v1/courses/mixed-sample/",
                "/api/v1/questions/hindi-sample-question/"):  # fmt: skip
        assert client.get(url, {"locale": locale}).status_code == 200, url
    mixed = client.get("/api/v1/courses/mixed-sample/", {"locale": locale}).json()
    slugs = [lesson["slug"] for c in mixed["chapters"] for lesson in c["lessons"]]
    assert slugs == ["lesson-1", "hindi-only-lesson", "lesson-2"]
    page = client.get("/api/v1/cms/pages/resolve/", {"path": "/hindi-sample", "locale": locale})
    assert page.status_code == 200
