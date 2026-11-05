"""My Learning, "Continue learning", rings and paths (US4, FR-020-FR-024)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from courses.models import LearningPath, LessonPage, PathItem
from courses.tests.factories import course, site
from learning.lists import CONTINUE_LIMIT, PAGE_SIZE
from learning.models import LessonProgress

pytestmark = pytest.mark.django_db

BASE = "/api/v1/me/learning"


def lessons(page):
    return list(LessonPage.objects.descendant_of(page).order_by("path"))


def touch(user, page, done=0, started=True, minutes_ago=0):
    """`done` lessons of the course complete; otherwise one touched."""
    now = timezone.now() - timedelta(minutes=minutes_ago)
    for lesson in lessons(page)[: done or (1 if started else 0)]:
        LessonProgress.objects.create(
            user=user, lesson=lesson, last_touched_at=now, completed_at=now if done else None
        )


def make(slug, count=2):
    return course(chapters=1, lessons=count, resource_lesson=False, slug=slug, title=slug.title())


@pytest.fixture(autouse=True)
def _site():
    site()


def slugs(body):
    return [row["course"]["slug"] for row in body["results"]]


def test_sections_hold_the_right_courses_newest_first(api, learner):
    old, recent, finished = make("old"), make("recent"), make("finished")
    make("untouched")
    touch(learner, old, minutes_ago=30)
    touch(learner, recent, minutes_ago=1)
    touch(learner, finished, done=2)
    in_progress = api.get(f"{BASE}/courses/", {"status": "in_progress"}).json()
    assert slugs(in_progress) == ["recent", "old"] and in_progress["count"] == 2
    assert slugs(api.get(f"{BASE}/courses/", {"status": "completed"}).json()) == ["finished"]
    first = in_progress["results"][0]
    assert first["progress"]["resume"]["path"] == "/courses/recent/lesson-1-1"
    assert first["progress"]["course_key"] == first["course"]["key"]


def test_a_new_learner_has_empty_lists(api):
    make("any")
    assert api.get(f"{BASE}/courses/", {"status": "in_progress"}).json()["results"] == []
    assert api.get(f"{BASE}/continue/").json() == []
    assert api.get(f"{BASE}/paths/").json()["results"] == []


def test_paging(api, learner):
    for index in range(PAGE_SIZE + 1):
        touch(learner, make(f"c{index}"), minutes_ago=index)
    first = api.get(f"{BASE}/courses/", {"status": "in_progress"}).json()
    assert len(first["results"]) == PAGE_SIZE and first["next_page"] == 2
    second = api.get(f"{BASE}/courses/", {"status": "in_progress", "page": 2}).json()
    assert len(second["results"]) == 1 and second["next_page"] is None


def test_bad_query_is_a_400(api):
    assert api.get(f"{BASE}/courses/", {"status": "nonsense"}).status_code == 400
    assert api.get(f"{BASE}/courses/", {"status": "completed", "page": 0}).status_code == 400


def test_continue_is_limited_and_leaves_out_completed(api, learner):
    for index in range(CONTINUE_LIMIT + 1):
        touch(learner, make(f"c{index}"), minutes_ago=index + 1)
    touch(learner, make("finished"), done=2)
    body = api.get(f"{BASE}/continue/").json()
    assert len(body) == CONTINUE_LIMIT
    assert body[0]["course"]["slug"] == "c0"
    assert all(row["course"]["slug"] != "finished" for row in body)
    assert all(row["course"]["slug"] != f"c{CONTINUE_LIMIT}" for row in body)


def test_unpublished_course_is_left_out_and_returns(api, learner):
    page = make("gone")
    touch(learner, page)
    page.unpublish()
    assert api.get(f"{BASE}/continue/").json() == []
    assert LessonProgress.objects.filter(user=learner).exists()
    page.save_revision().publish()
    assert [row["course"]["slug"] for row in api.get(f"{BASE}/continue/").json()] == ["gone"]


def test_ring_summaries_leave_out_courses_without_progress(api, learner):
    started, untouched = make("started"), make("untouched")
    touch(learner, started, done=1)
    keys = f"{started.translation_key},{untouched.translation_key},not-a-uuid"
    body = api.get("/api/v1/me/progress/courses/", {"keys": keys}).json()
    assert [row["course_key"] for row in body] == [str(started.translation_key)]
    assert body[0]["percent"] == 50


def test_ring_keys_are_limited(api):
    keys = ",".join(["00000000-0000-4000-8000-000000000000"] * 49)
    assert api.get("/api/v1/me/progress/courses/", {"keys": keys}).status_code == 400


def make_path(*courses):
    path = LearningPath.objects.create(
        title="Foundations", slug="foundations", description="", level="beginner", live=True,
        locale=courses[0].locale,
    )  # fmt: skip
    for order, page in enumerate(courses):
        PathItem.objects.create(path=path, course=page, sort_order=order)
    return path


def test_path_progress_and_continue_goes_to_first_unfinished(api, learner):
    first, second = make("first"), make("second")
    path = make_path(first, second)
    touch(learner, first, done=2)
    touch(learner, second)
    body = api.get(f"{BASE}/paths/{path.translation_key}/").json()
    assert body["next_course"]["path"] == "/courses/second"
    assert [row["progress"]["status"] for row in body["courses"]] == ["completed", "in_progress"]
    assert api.get(f"{BASE}/paths/").json()["results"][0]["key"] == str(path.translation_key)


def test_path_with_nothing_left_has_no_continue(api, learner):
    only = make("only")
    path = make_path(only)
    touch(learner, only, done=2)
    assert api.get(f"{BASE}/paths/{path.translation_key}/").json()["next_course"] is None


def test_unknown_path_is_a_404(api):
    url = f"{BASE}/paths/00000000-0000-4000-8000-000000000000/"
    assert api.get(url).status_code == 404


def test_other_users_records_stay_out(api, other):
    page = make("theirs")
    touch(other, page)
    assert api.get(f"{BASE}/continue/").json() == []
    response = api.get("/api/v1/me/progress/courses/", {"keys": str(page.translation_key)})
    assert response.json() == []
