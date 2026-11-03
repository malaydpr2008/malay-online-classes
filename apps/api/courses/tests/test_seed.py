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
