"""Getting started: every step ticks itself from the site's data (US3, SC-006)."""

from __future__ import annotations

import re

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from cms.models import HomePage, SiteSettings
from cms.tests.factories import build_site, staff_client
from courses.models import ChapterPage
from courses.tests.factories import course, subject
from videos.models import Provider, Status, VideoAsset
from workspace import checklist, preferences
from ytsync.tests.factories import make_link

pytestmark = pytest.mark.django_db

HOME = "/cms-admin/"


def state() -> dict[str, bool]:
    return {step.key: step.done for step in checklist.steps()}


def page_of(client: Client, url: str = HOME) -> str:
    return client.get(url).content.decode()


def steps_on(page: str) -> dict[str, bool]:
    found = re.findall(r'data-testid="step-([a-z]+)" data-done="(true|false)"', page)
    return {key: done == "true" for key, done in found}


@pytest.fixture
def fresh():
    """A site as set-up leaves it: pages exist, nothing else does."""
    build_site()


def test_a_fresh_site_has_every_step_open(fresh):
    assert state() == {
        "donations": False,
        "subject": False,
        "video": False,
        "course": False,
        "home": False,
        "playlist": False,
        "staff": False,
    }
    optional = {step.key for step in checklist.steps() if step.optional}
    assert optional == {"playlist", "staff"}


def test_each_step_ticks_itself_when_the_site_changes(fresh):
    settings = SiteSettings.load()
    settings.upi_vpa = "test@upi"
    settings.save()
    assert state()["donations"]

    subject()
    assert state()["subject"]

    VideoAsset.objects.create(title="Failed upload", status=Status.FAILED)
    assert not state()["video"]
    VideoAsset.objects.create(title="Lecture", status=Status.READY, stream_path="videos/t")
    assert state()["video"]

    course(chapters=1, lessons=1, resource_lesson=False, publish=False)
    assert not state()["course"]  # a draft course is not on the website
    published = course(
        title="Geometry", slug="geometry", chapters=1, lessons=1, resource_lesson=False
    )
    assert state()["course"]

    admin, _ = make_user("owner@example.com", totp=True, role=roles.SUPER_ADMIN)
    home = HomePage.objects.get(locale__language_code="en")
    home.save_revision()  # set-up and seeds save without a user
    assert not state()["home"]
    home.save_revision(user=admin)
    assert state()["home"]

    assert not state()["staff"]  # one staff member with two-factor is not two
    make_user("second@example.com", totp=True, role=roles.ADMIN)
    make_user("no-2fa@example.com", role=roles.ADMIN)
    assert state()["staff"]

    assert not state()["playlist"]
    chapter = ChapterPage.objects.descendant_of(published).first()
    make_link(chapter=chapter)
    assert all(state().values())


def test_a_youtube_video_counts_as_the_first_video(fresh):
    VideoAsset.objects.create(
        title="Talk", provider=Provider.YOUTUBE, youtube_id="abc123def45", duration_seconds=60
    )
    assert state()["video"]


def test_admin_sees_the_steps_with_links_and_progress(fresh):
    subject()
    client = staff_client("admin@example.com", roles.ADMIN)
    page = page_of(client)
    shown = steps_on(page)
    assert list(shown) == ["donations", "subject", "video", "course", "home", "playlist", "staff"]
    assert shown["subject"] and not shown["donations"]
    assert "(1 of 7 done)" in page
    for link in re.findall(r'class="button button-small" href="([^"]+)">Open<', page):
        response = client.get(link, follow=True)
        assert response.status_code == 200, link


def test_the_list_gives_way_to_one_line_when_the_required_steps_are_done(fresh):
    settings = SiteSettings.load()
    settings.upi_vpa = "test@upi"
    settings.save()
    VideoAsset.objects.create(title="Lecture", status=Status.READY, stream_path="videos/t")
    course(chapters=1, lessons=1, resource_lesson=False)
    client = staff_client("admin@example.com", roles.ADMIN)
    admin = get_user_model().objects.get(email="admin@example.com")
    HomePage.objects.get(locale__language_code="en").save_revision(user=admin)

    first = page_of(client)
    assert 'data-testid="workspace-checklist-done"' in first and "step-donations" not in first
    again = page_of(client)  # shown once, then never mentioned
    assert "workspace-checklist" not in again


def test_dismissing_hides_the_list_for_that_person_and_it_can_be_brought_back(fresh):
    client = staff_client("admin@example.com", roles.ADMIN)
    other = staff_client("other-admin@example.com", roles.ADMIN)
    # the dismiss button calls Wagtail's own endpoint with the list's id
    response = client.patch(
        "/cms-admin/dismissibles/",
        {preferences.CHECKLIST: True},
        content_type="application/json",
    )
    assert response.status_code == 200

    hidden = page_of(client)
    assert "step-donations" not in hidden
    assert 'data-testid="workspace-checklist-restore"' in hidden
    assert "step-donations" in page_of(other)

    assert "step-donations" in page_of(client, f"{HOME}?checklist=show")
    assert "step-donations" in page_of(client)


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER, roles.INSTRUCTOR])
def test_other_roles_never_see_the_list(fresh, role):
    client = staff_client("someone@example.com", role)
    assert "workspace-checklist" not in page_of(client)
    assert "workspace-checklist" not in page_of(client, f"{HOME}?checklist=show")
