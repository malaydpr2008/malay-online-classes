"""The workspace through the browser's eyes: dashboard, menu, reports, look-ups, per role.

Covers US1 (attention, KPIs), US2 (branding, menu), US4 (course analytics), US5 (Learners, audit)
and the role matrix of contracts/workspace.md (SC-004, SC-007).
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.test import Client

from accounts import roles
from accounts.models import AuthEvent
from cms.tests.factories import staff_client
from courses.models import CourseInstructor, CoursePage, Instructor
from courses.tests.factories import course, site
from donations.models import DonationIntent
from engagement.models import Comment
from qa.tests.factories import suggestion
from videos.models import Status, VideoAsset
from workspace import branding
from workspace.menu import KNOWN
from ytsync.models import ProblemKind, SyncProblem

from .conftest import learners, lessons_of, touch

pytestmark = pytest.mark.django_db

HOME = "/cms-admin/"
COURSES = "/cms-admin/reports/courses/"
LEARNERS = "/cms-admin/reports/learners/"
AUDIT = "/cms-admin/reports/audit/"
SHARES = "/cms-admin/reports/shares/"
STAFF_ROLES = [roles.ADMIN, roles.CONTENT_EDITOR, roles.REVIEWER, roles.INSTRUCTOR]


def let_instructors_in() -> None:
    """What the owner would grant to open course analytics to Instructors (not the default)."""
    from django.contrib.auth.models import Group, Permission

    wanted = Permission.objects.filter(
        codename__in=["access_admin", "view_course_analytics"],
        content_type__app_label__in=["wagtailadmin", "workspace"],
    )
    Group.objects.get(name=roles.INSTRUCTOR).permissions.add(*wanted)


def client_for(role: str, email: str | None = None) -> Client:
    if role == roles.INSTRUCTOR:
        let_instructors_in()
    return staff_client(email or f"{role.lower().replace(' ', '-')}@example.com", role)


def test_instructors_cannot_open_the_workspace_until_they_are_granted_access():
    client = staff_client("plain-instructor@example.com", roles.INSTRUCTOR)
    for url in (HOME, COURSES):
        assert client.get(url).status_code in (302, 403)


def html(client: Client, url: str = HOME) -> str:
    response = client.get(url)
    assert response.status_code == 200, (url, response.status_code)
    return response.content.decode()


def has_testid(page: str, name: str) -> bool:
    return f'data-testid="{name}"' in page


@pytest.fixture
def algebra():
    site()
    return course(chapters=1, lessons=3, resource_lesson=False)


@pytest.fixture
def waiting(algebra):
    """One waiting item of every kind (two comments)."""
    author = learners(1, "author")[0]
    ref = {
        "content_type": ContentType.objects.get_for_model(CoursePage),
        "object_id": algebra.pk,
    }
    Comment.objects.create(author=author, text="Held one", state="held", **ref)
    Comment.objects.create(author=author, text="Held two", state="held", **ref)
    suggestion(author)
    DonationIntent.objects.create(name="Asha", message="Thanks", amount_paise=50000)
    VideoAsset.objects.create(title="Broken upload", status=Status.FAILED)
    SyncProblem.objects.create(kind=ProblemKind.KEY_REJECTED)


def sidebar(page: str) -> str:
    """The side menu's data (Wagtail renders it as JSON props for its sidebar component)."""
    found = re.search(r'id="wagtail-sidebar-props"[^>]*>(.*?)</script>', page, re.S)
    assert found, "no sidebar props"
    return found.group(1)


def menu_names(page: str) -> list[str]:
    return re.findall(r'"name": "([a-z0-9-]+)"', sidebar(page))


# ── US1: needs your attention ──────────────────────────────────────────────────────────────


def attention_of(page: str) -> dict[str, int]:
    found = re.findall(
        r'data-testid="attention-([a-z]+)">\s*<span class="workspace-card__number">(\d+)<', page
    )
    return {key: int(count) for key, count in found}


def test_admin_sees_every_kind_of_waiting_work_with_its_count(waiting):
    page = html(client_for(roles.ADMIN))
    assert attention_of(page) == {
        "comments": 2,
        "questions": 1,
        "donations": 1,
        "videos": 1,
        "sync": 1,
    }
    assert 'href="/cms-admin/snippets/donations/donationintent/?status=unverified"' in page
    assert 'href="/cms-admin/snippets/videos/videoasset/?status=failed"' in page
    assert 'href="/cms-admin/snippets/engagement/commentforreview/"' in page
    assert 'href="/cms-admin/youtube-sync/"' in page


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        (roles.REVIEWER, {"comments", "questions", "sync"}),
        (roles.CONTENT_EDITOR, {"questions", "videos", "sync"}),
        (roles.INSTRUCTOR, set()),
    ],
)
def test_each_role_sees_only_the_work_it_may_act_on(waiting, role, expected):
    page = html(client_for(role))
    assert set(attention_of(page)) == expected
    # an Instructor has no queue at all, so the block is absent rather than "all handled"
    assert has_testid(page, "workspace-attention") is bool(expected)


def test_every_attention_link_opens_for_the_role_that_sees_it(waiting):
    for role in (roles.ADMIN, roles.REVIEWER, roles.CONTENT_EDITOR):
        client = client_for(role)
        page = html(client)
        links = re.findall(r'class="workspace-card" href="([^"]+)" data-testid="attention-', page)
        assert links
        for link in links:
            assert client.get(link).status_code == 200, (role, link)


def test_nothing_waiting_says_so(algebra):
    page = html(client_for(roles.ADMIN))
    assert attention_of(page) == {}
    assert has_testid(page, "attention-none")


def test_the_menu_shows_the_same_counts(waiting):
    props = sidebar(html(client_for(roles.ADMIN)))
    assert "Comments to review (2)" in props
    assert "Suggested questions (1)" in props


# ── US1: KPIs ──────────────────────────────────────────────────────────────────────────────


def kpi_numbers(page: str) -> list[int]:
    cards = page.split('data-testid="kpi"')[1:]
    return [int(re.search(r"workspace-card__number\">(\d+)<", card).group(1)) for card in cards]  # type: ignore[union-attr]


def test_admin_sees_the_kpis_on_login(algebra):
    one, two, _ = lessons_of(algebra)
    people = learners(3)
    touch(people[0], one, done=True)
    touch(people[0], two, done=True)
    touch(people[1], one)

    page = html(client_for(roles.ADMIN))
    assert kpi_numbers(page) == [3, 2, 2]  # new learners, active learners, completions
    assert "Algebra basics" in page.split('data-testid="top-courses"')[1]
    assert "not counted" in page  # visitors who are not signed in
    assert 'aria-current="true" data-testid="period-30"' in page


def test_the_chosen_period_is_remembered(algebra):
    client = client_for(roles.ADMIN)
    assert 'aria-current="true" data-testid="period-7"' in html(client, f"{HOME}?period=7")
    assert 'aria-current="true" data-testid="period-7"' in html(client)
    # a value that isn't a period is ignored: the remembered one stays
    assert 'aria-current="true" data-testid="period-7"' in html(client, f"{HOME}?period=bogus")
    assert 'aria-current="true" data-testid="period-90"' in html(client, f"{HOME}?period=90")


def test_an_empty_site_shows_zeros_without_errors():
    site()
    page = html(client_for(roles.ADMIN))
    assert kpi_numbers(page) == [0, 0, 0]
    assert "No earlier data to compare" in page
    assert "No learner has studied in this period yet" in page


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER, roles.INSTRUCTOR])
def test_other_roles_see_no_kpis_and_no_checklist(algebra, role):
    learners(2)
    page = html(client_for(role))
    assert not has_testid(page, "workspace-kpis")
    assert not has_testid(page, "workspace-checklist")
    assert "@example.com" not in page.replace(f"{role.lower().replace(' ', '-')}@example.com", "")


def test_the_dashboard_stays_within_its_query_ceiling(waiting, django_assert_max_num_queries):
    client = client_for(roles.ADMIN)
    with django_assert_max_num_queries(70):  # cold: metrics computed, session, permissions, menu
        html(client)
    # warm: the numbers come from the cache. Slice 018c adds a fixed few (never per row): the
    # Hindi to update count (pages, saved blocks) and the quick actions' sections (home, courses,
    # blogs); slice 021 two counts (join requests, posts that failed)
    with django_assert_max_num_queries(52):
        html(client)


# ── US2: branding and menu ─────────────────────────────────────────────────────────────────


def test_the_workspace_carries_the_sites_name_logo_and_colours(algebra):
    page = html(client_for(roles.ADMIN))
    assert "workspace/logo.png" in page
    assert re.search(r"<title>[^<]*Malay Online Classes</title>", page)
    assert "workspace/workspace.css" in page
    assert 'rel="icon"' in page and "wagtailadmin/images/favicon.ico" not in page


def test_the_logo_is_the_websites_logo():
    ours = Path(settings.BASE_DIR) / "workspace/static/workspace/logo.png"
    theirs = Path(settings.BASE_DIR).parent / "web/public/logo.png"
    assert (
        hashlib.sha256(ours.read_bytes()).digest() == hashlib.sha256(theirs.read_bytes()).digest()
    )


def test_every_colour_pair_reaches_aa():
    for text, background, what in branding.PAIRS:
        assert branding.contrast(text, background) >= 4.5, what


def test_the_stylesheet_uses_the_palette():
    css = (Path(settings.BASE_DIR) / "workspace/static/workspace/workspace.css").read_text()
    for colour in (branding.AMBER, branding.ON_AMBER, branding.LINK_DARK):
        assert colour in css
    assert "--w-color-primary-hue: 221.5" in css and "--w-color-secondary-hue: 224" in css


def top_level(page: str) -> list[str]:
    """Names in menu order, without the children of submenus."""
    names = menu_names(page)
    children = {
        "images", "documents", "snippets", "subjects", "tags", "instructors", "learning-paths",
        "videos", "youtube-sync", "comments-to-review", "suggested-questions",
    }  # fmt: skip
    wanted = ["dashboard", "explorer", "content", "courses", "community", "donations",
              "reports", "settings", "help"]  # fmt: skip
    return [name for name in names if name in wanted and name not in children]


def test_admin_menu_is_grouped_by_job_in_order(algebra):
    page = html(client_for(roles.ADMIN))
    assert top_level(page) == [
        "dashboard", "explorer", "content", "courses", "community", "donations", "reports",
        "settings", "help",
    ]  # fmt: skip
    names = menu_names(page)
    inside = [
        "course-analytics",
        "shares",
        "learners",
        "audit",
        "hindi-to-update",  # slice 018c
        "users-and-roles",
        "comments-to-review",
        "suggested-questions",
        "videos",
        "youtube-sync",
    ]
    for expected in inside:
        assert expected in names, expected
    assert "Menus, footer and more" in sidebar(page)


@pytest.mark.parametrize(
    ("role", "present", "absent"),
    [
        (
            roles.REVIEWER,
            {"dashboard", "explorer", "content", "courses", "community"},
            {"donations", "settings", "course-analytics", "learners", "audit", "shares",
             "hindi-to-update"},
        ),
        (
            roles.CONTENT_EDITOR,
            {"dashboard", "explorer", "content", "courses", "community", "suggested-questions",
             "hindi-to-update"},
            {"donations", "comments-to-review", "course-analytics", "learners", "audit"},
        ),
        (
            roles.INSTRUCTOR,
            {"dashboard", "reports", "course-analytics"},
            {"content", "courses", "community", "donations", "settings", "learners", "audit",
             "shares", "explorer"},
        ),
    ],
)  # fmt: skip
def test_each_role_sees_only_its_groups(algebra, role, present, absent):
    names = set(menu_names(html(client_for(role))))
    assert present <= names, present - names
    assert not (absent & names), absent & names


@pytest.mark.parametrize("role", [roles.ADMIN, *STAFF_ROLES[1:]])
def test_every_item_in_a_roles_menu_opens(algebra, role):
    client = client_for(role)
    urls = set(re.findall(r'"url": "(/cms-admin/[^"]*)"', sidebar(html(client))))
    assert urls
    for url in sorted(urls):
        response = client.get(url, follow=True)  # site settings redirects to its one record
        assert response.status_code == 200, (role, url)
        assert response.request["PATH_INFO"].startswith("/cms-admin/"), (role, url)


def test_every_item_is_grouped():
    """A new top-level item must be given a place in workspace/menu.py (GROUPS or ORDER)."""
    from wagtail.admin.menu import admin_menu

    names = {item.name for item in admin_menu.registered_menu_items}
    assert names <= KNOWN, f"not placed in the workspace menu: {sorted(names - KNOWN)}"


# ── the role matrix for the new pages ──────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        (roles.ADMIN, {COURSES, LEARNERS, AUDIT, SHARES}),
        (roles.SUPER_ADMIN, {COURSES, LEARNERS, AUDIT, SHARES}),
        (roles.INSTRUCTOR, {COURSES}),
        (roles.CONTENT_EDITOR, set()),
        (roles.REVIEWER, set()),
    ],
)
def test_report_pages_open_only_for_the_roles_in_the_matrix(algebra, role, allowed):
    client = client_for(role)
    learner = learners(1)[0]
    for url in (COURSES, LEARNERS, AUDIT, SHARES, f"{LEARNERS}{learner.pk}/"):
        expected = url in allowed or (url.startswith(LEARNERS) and LEARNERS in allowed)
        status = client.get(url).status_code
        assert (status == 200) is expected, (role, url, status)
        if not expected:
            assert status in (302, 403)


def test_anonymous_and_staff_without_two_factor_are_sent_away(algebra):
    assert Client().get(COURSES).status_code == 302
    from accounts.tests.test_admin_2fa import headless_login, make_user

    make_user("no-2fa@example.com", role=roles.ADMIN)
    client = Client()
    headless_login(client, "no-2fa@example.com")
    for url in (HOME, COURSES, LEARNERS, AUDIT):
        response = client.get(url)
        assert response.status_code == 302 and "/cms-admin" not in response["Location"]


def test_the_pages_are_read_only(algebra):
    client = client_for(roles.ADMIN)
    learner = learners(1)[0]
    for url in (COURSES, LEARNERS, AUDIT, f"{LEARNERS}{learner.pk}/"):
        assert client.post(url, {}).status_code == 405


# ── US4: course analytics ──────────────────────────────────────────────────────────────────


def ten_six_three(page):
    one, two, three = lessons_of(page)
    for index, person in enumerate(learners(10)):
        touch(person, one, done=True)
        touch(person, two, done=index < 6)
        if index < 6:
            touch(person, three, done=index < 3)


def cells(row: str) -> list[str]:
    return [re.sub(r"<[^>]+>", "", cell).strip() for cell in row.split("<td")[1:]]


def test_course_report_shows_started_completed_rate_and_drop_off(algebra):
    ten_six_three(algebra)
    client = client_for(roles.ADMIN)
    page = html(client, COURSES)
    row = page.split('data-testid="analytics-row"')[1].split("</tr>")[0]
    assert [cell.split(">")[-1] for cell in cells(row)] == [
        "Algebra basics", "3", "10", "3", "30 %", "Lesson 1.2",
    ]  # fmt: skip

    funnel = html(client, f"{COURSES}{algebra.pk}/")
    rows = funnel.split('data-testid="funnel-row"')[1:]
    assert len(rows) == 3
    assert 'data-drop-off="true"' in rows[1] and "Most learners stop here" in rows[1]
    assert 'data-drop-off="true"' not in rows[0] + rows[2]


def test_the_download_has_the_screens_numbers_and_no_personal_data(algebra):
    ten_six_three(algebra)
    client = client_for(roles.ADMIN)
    response = client.get(f"{COURSES}?export=csv&period=30")
    assert response["Content-Type"].startswith("text/csv")
    table = list(csv.reader(io.StringIO(response.content.decode())))
    assert table[0] == [
        "Course", "Lessons", "Learners started", "Learners completed", "Completion rate (%)",
        "Drop-off lesson",
    ]  # fmt: skip
    assert table[1] == ["Algebra basics", "3", "10", "3", "30", "Lesson 1.2"]
    assert "@" not in response.content.decode()

    event = AuthEvent.objects.get(event=AuthEvent.Event.REPORT_EXPORTED)
    assert event.actor_label == "admin@example.com"
    assert event.detail == {"report": "course analytics", "period": "30"}


def test_an_instructor_sees_only_their_own_courses_and_no_names(algebra):
    other = course(title="Geometry", slug="geometry", chapters=1, lessons=1, resource_lesson=False)
    ten_six_three(algebra)
    client = client_for(roles.INSTRUCTOR, "teacher@example.com")
    from django.contrib.auth import get_user_model

    teacher = get_user_model().objects.get(email="teacher@example.com")
    person = Instructor.objects.create(name="Teacher", user=teacher)
    CourseInstructor.objects.create(page=algebra, instructor=person)

    page = html(client, COURSES)
    assert "Algebra basics" in page and "Geometry" not in page
    assert "You see the courses you teach" in page
    assert client.get(f"{COURSES}{algebra.pk}/").status_code == 200
    assert client.get(f"{COURSES}{other.pk}/").status_code == 404
    everything = page + html(client, f"{COURSES}{algebra.pk}/") + html(client)
    assert not re.search(r"l\d@example\.com", everything)


def test_an_instructor_without_a_course_gets_an_explanation(algebra):
    page = html(client_for(roles.INSTRUCTOR), COURSES)
    assert has_testid(page, "analytics-empty") and "lists you as its instructor" in page


def test_a_course_that_is_not_public_has_no_report_page(algebra):
    client = client_for(roles.ADMIN)
    algebra.unpublish()
    assert client.get(f"{COURSES}{algebra.pk}/").status_code == 404
    assert has_testid(html(client, COURSES), "analytics-empty")


def test_period_and_sorting_are_taken_from_the_address(algebra):
    course(title="Geometry", slug="geometry", chapters=1, lessons=1, resource_lesson=False)
    client = client_for(roles.ADMIN)
    page = html(client, f"{COURSES}?period=all&sort=title")
    assert page.index("Algebra basics") < page.index("Geometry")
    assert 'period=all&amp;sort=title" aria-current="true"' in page
    assert client.get(f"{COURSES}?period=1000&sort=;drop").status_code == 200


# ── US5: Learners and audit ────────────────────────────────────────────────────────────────


def test_admin_finds_a_learner_by_part_of_their_name_or_email(algebra):
    from django.contrib.auth import get_user_model

    User = get_user_model()
    User.objects.create_user(email="priya@example.com", password="x-Pass-12345",
                             full_name="Priya Sharma")  # fmt: skip
    User.objects.create_user(email="ravi@example.com", password="x-Pass-12345")
    client = client_for(roles.ADMIN)

    page = html(client, f"{LEARNERS}?q=priy")
    assert "priya@example.com" in page and "ravi@example.com" not in page
    assert "Priya Sharma" in html(client, f"{LEARNERS}?q=sharma")
    assert has_testid(html(client, f"{LEARNERS}?q=nobody-at-all"), "learners-empty")
    only_learners = html(client, f"{LEARNERS}?role=learners").split('id="main"')[1]
    assert "admin@example.com" not in only_learners and "ravi@example.com" in only_learners


def test_a_learners_page_shows_account_facts_and_never_their_progress(algebra):
    person = learners(1)[0]
    touch(person, lessons_of(algebra)[0], done=True)
    client = client_for(roles.ADMIN)

    page = html(client, f"{LEARNERS}{person.pk}/")
    assert "l0@example.com" in page and "Signs in with" in page and "Email" in page
    assert f"/admin/accounts/user/{person.pk}/change/" in page
    assert "Algebra basics" not in page and "Lesson 1.1" not in page  # slice 005 FR-027
    assert "<form" not in page.split('id="main"')[1]

    event = AuthEvent.objects.get(event=AuthEvent.Event.LEARNER_VIEWED)
    assert (event.actor_label, event.target) == ("admin@example.com", person)
    assert "Learner looked up" in html(client, f"{AUDIT}?kind=lookups")


def test_a_deleted_account_cannot_be_found(algebra):
    person = learners(1)[0]
    client = client_for(roles.ADMIN)
    pk = person.pk
    person.delete()
    assert client.get(f"{LEARNERS}{pk}/").status_code == 404
    assert "l0@example.com" not in html(client, f"{LEARNERS}?q=l0")


def test_the_audit_page_lists_staff_events_and_decisions_newest_first(algebra, waiting):
    from engagement import services

    client = client_for(roles.ADMIN)
    from django.contrib.auth import get_user_model

    admin = get_user_model().objects.get(email="admin@example.com")
    comment = Comment.objects.filter(state="held")[0]
    services.approve(comment.pk, admin)

    page = html(client, AUDIT)
    assert "Signed in" in page  # the Admin's own sign-in
    assert "Comment changed" in page and f"comment #{comment.pk}" in page
    assert "Held one" not in page and "Held two" not in page  # never what a learner wrote
    moments = re.findall(r"<td>(\d+ \w+ \d{4}, \d\d:\d\d)</td>", page)
    from datetime import datetime

    stamps = [datetime.strptime(moment, "%d %b %Y, %H:%M") for moment in moments]
    assert stamps and stamps == sorted(stamps, reverse=True)

    only = html(client, f"{AUDIT}?kind=comments")
    assert "Comment changed" in only and "Signed in" not in only
    assert has_testid(html(client, f"{AUDIT}?staff=nobody@example.com"), "audit-empty")
    assert "Signed in" in html(client, f"{AUDIT}?staff=admin@example.com&kind=sign_in")


def test_a_learners_own_sign_ins_are_not_in_the_staff_audit(algebra):
    person = learners(1)[0]
    AuthEvent.objects.create(event=AuthEvent.Event.LOGIN_SUCCEEDED, actor=person,
                             actor_label=person.email)  # fmt: skip
    page = html(client_for(roles.ADMIN), AUDIT).split('id="main"')[1]
    assert "l0@example.com" not in page and "admin@example.com" in page
