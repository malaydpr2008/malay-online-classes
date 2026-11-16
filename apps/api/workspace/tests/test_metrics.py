"""Every number equals an independent count of the same data (SC-003; US1.4-1.6, US4)."""

from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model

from courses.models import LessonPage
from courses.public import public_courses
from courses.tests.factories import course, site, translate_course
from learning.models import LessonProgress
from workspace import metrics, periods

from .conftest import days_ago, learners, lessons_of, touch

pytestmark = pytest.mark.django_db


def all_courses():
    return list(public_courses())


@pytest.fixture
def algebra():
    site()
    return course(chapters=1, lessons=3, resource_lesson=False)


def report_row(period_days=30, slug="algebra-basics"):
    rows = metrics.course_report(periods.period(period_days), all_courses())
    by_title = {row.title: row for row in rows}
    return by_title["Algebra basics"] if slug == "algebra-basics" else by_title[slug]


# ── KPIs ───────────────────────────────────────────────────────────────────────────────────


def test_kpis_equal_independent_counts(algebra):
    one, two, _ = lessons_of(algebra)
    people = learners(4)
    touch(people[0], one, done=True, at=days_ago(1))
    touch(people[0], two, done=True, at=days_ago(1))
    touch(people[1], one, at=days_ago(2))
    touch(people[2], one, done=True, at=days_ago(40))  # previous period
    # people[3] signed up and did nothing

    found = metrics.kpis(periods.period(30), all_courses())

    User = get_user_model()
    assert found.new_learners.value == User.objects.filter(is_staff=False).count() == 4
    rows = LessonProgress.objects.all()
    start = periods.period(30).start
    assert start is not None
    recent = [row for row in rows if row.last_touched_at >= start]
    assert found.active_learners.value == len({row.user_id for row in recent}) == 2
    assert found.completions.value == sum(1 for row in recent if row.completed_at) == 2
    assert found.active_learners.previous == 1
    assert found.completions.previous == 1
    assert [(top.title, top.active, top.completions) for top in found.top_courses] == [
        ("Algebra basics", 2, 2)
    ]


def test_staff_accounts_are_not_new_learners(algebra):
    User = get_user_model()
    staff = User.objects.create_user(email="staff@example.com", password="x-Pass-12345")
    User.objects.filter(pk=staff.pk).update(is_staff=True)
    learners(1)
    assert metrics.kpis(periods.period(7), all_courses()).new_learners.value == 1


def test_lessons_the_public_cannot_see_are_not_counted(algebra):
    one, two, _ = lessons_of(algebra)
    person = learners(1)[0]
    touch(person, one, done=True)
    touch(person, two, done=True)
    two.unpublish()

    found = metrics.kpis(periods.period(7), all_courses())
    assert found.completions.value == 1


def test_an_unpublished_course_is_not_counted(algebra):
    one = lessons_of(algebra)[0]
    touch(learners(1)[0], one, done=True)
    algebra.unpublish()

    found = metrics.kpis(periods.period(7), all_courses())
    assert (found.active_learners.value, found.completions.value, found.top_courses) == (0, 0, [])


def test_an_empty_site_shows_zeros_and_no_change():
    found = metrics.kpis(periods.period(30), [])
    assert found.new_learners.value == 0 and found.new_learners.change == ""
    assert found.top_courses == []


@pytest.mark.parametrize(
    ("value", "previous", "change", "direction"),
    [
        (5, 4, "+25 %", "up"),
        (9, 10, "-10 %", "down"),
        (3, 0, "new", "up"),
        (0, 0, "", "flat"),
        (4, 4, "no change", "flat"),
        (0, 3, "-100 %", "down"),
        (7, None, "", "flat"),
    ],
)
def test_change_against_the_previous_period(value, previous, change, direction):
    kpi = metrics.Kpi(value, previous)
    assert (kpi.change, kpi.direction) == (change, direction)


def test_top_courses_are_ranked_by_active_learners_and_limited_to_five():
    site()
    people = learners(7)
    for index in range(6):
        page = course(
            title=f"Course {index}", slug=f"course-{index}", chapters=1, lessons=1,
            resource_lesson=False,
        )  # fmt: skip
        for person in people[: index + 1]:
            touch(person, lessons_of(page)[0])

    top = metrics.kpis(periods.period(7), all_courses()).top_courses
    assert [(row.title, row.active) for row in top] == [
        ("Course 5", 6),
        ("Course 4", 5),
        ("Course 3", 4),
        ("Course 2", 3),
        ("Course 1", 2),
    ]


# ── course analytics ───────────────────────────────────────────────────────────────────────


def ten_six_three(page):
    """10 start; all 10 reach lesson 2; 6 complete it and go on; 3 finish everything."""
    one, two, three = lessons_of(page)
    people = learners(10)
    for index, person in enumerate(people):
        touch(person, one, done=True)
        touch(person, two, done=index < 6)
        if index < 6:
            touch(person, three, done=index < 3)
    return people


def test_started_completed_rate_and_drop_off(algebra):
    ten_six_three(algebra)
    row = report_row()
    assert (row.started, row.completed, row.rate, row.lessons) == (10, 3, 30, 3)
    assert row.drop_off == "Lesson 1.2"
    assert [(r.title, r.started, r.completed, r.is_drop_off) for r in row.funnel] == [
        ("Lesson 1.1", 10, 10, False),
        ("Lesson 1.2", 10, 6, True),
        ("Lesson 1.3", 6, 3, False),
    ]


def test_a_tie_names_the_earlier_lesson_and_the_last_lesson_is_never_the_drop_off():
    site()
    page = course(chapters=1, lessons=4, resource_lesson=False)
    one, two, three, four = lessons_of(page)
    for index, person in enumerate(learners(9)):
        touch(person, one)
        if index >= 3:  # 3 stop after lesson 1
            touch(person, two)
        if index >= 6:  # 3 stop after lesson 2
            touch(person, three)
            touch(person, four)  # nobody finishes lesson 4, yet it can't be the drop-off
    assert report_row().drop_off == "Lesson 1.1"


def test_fewer_than_five_learners_shows_counts_only(algebra):
    one = lessons_of(algebra)[0]
    for person in learners(4):
        touch(person, one, done=True)
    row = report_row()
    assert (row.started, row.rate, row.drop_off) == (4, None, "")
    assert not any(lesson.is_drop_off for lesson in row.funnel)


def test_the_period_counts_learners_who_started_in_it(algebra):
    one, two, _ = lessons_of(algebra)
    people = learners(8)
    for person in people[:5]:
        touch(person, one, first=days_ago(3), at=days_ago(3))
    for person in people[5:]:
        # started 60 days ago, still active yesterday: not part of the last 30 days' starters
        touch(person, one, first=days_ago(60), at=days_ago(60))
        touch(person, two, first=days_ago(1), at=days_ago(1))

    assert report_row(30).started == 5
    assert report_row(90).started == 8
    all_time = metrics.course_report(periods.period(None), all_courses())[0]
    assert all_time.started == LessonProgress.objects.values("user_id").distinct().count() == 8


def test_hidden_lessons_are_left_out_of_the_funnel_and_of_completion(algebra):
    people = ten_six_three(algebra)
    three = lessons_of(algebra)[2]
    three.unpublish()

    row = report_row()
    assert [lesson.title for lesson in row.funnel] == ["Lesson 1.1", "Lesson 1.2"]
    assert row.completed == 6  # every public lesson done
    assert row.started == len(people)


def test_language_versions_are_one_course(algebra):
    ten_six_three(algebra)
    translate_course(algebra)
    rows = metrics.course_report(periods.period(30), all_courses())
    assert [(row.title, row.started) for row in rows] == [("Algebra basics", 10)]


def test_a_course_nobody_started_is_listed_with_zeros(algebra):
    row = report_row()
    assert (row.started, row.completed, row.rate, row.drop_off) == (0, 0, None, "")


def test_courses_are_ordered_by_learners_started(algebra):
    other = course(title="Geometry", slug="geometry", chapters=1, lessons=1, resource_lesson=False)
    for person in learners(3):
        touch(person, lessons_of(other)[0])
    touch(learners(1, "x")[0], lessons_of(algebra)[0])
    rows = metrics.course_report(periods.period(30), all_courses())
    assert [row.title for row in rows] == ["Geometry", "Algebra basics"]


def test_only_the_given_courses_are_reported(algebra):
    other = course(title="Geometry", slug="geometry", chapters=1, lessons=1, resource_lesson=False)
    touch(learners(1)[0], lessons_of(other)[0])
    rows = metrics.course_report(periods.period(30), [algebra])
    assert [row.title for row in rows] == ["Algebra basics"]
    assert rows[0].started == 0


# ── cache ──────────────────────────────────────────────────────────────────────────────────


def test_results_are_reused_for_five_minutes(algebra, django_assert_num_queries):
    touch(learners(1)[0], lessons_of(algebra)[0])
    courses = all_courses()
    first = metrics.cached_course_report(periods.period(30), courses, "all")
    with django_assert_num_queries(0):
        again = metrics.cached_course_report(periods.period(30), courses, "all")
    assert first == again
    # a different period or scope is a different entry
    assert metrics.cached_course_report(periods.period(7), courses, "u1") == first


def test_reports_never_carry_a_learner(algebra):
    ten_six_three(algebra)
    text = repr(metrics.course_report(periods.period(30), all_courses()))
    text += repr(metrics.kpis(periods.period(30), all_courses()))
    assert "@example.com" not in text
    assert LessonPage.objects.count() == 3
