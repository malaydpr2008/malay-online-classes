"""GET /api/v1/me/pages/{id}/edit-link/ (018b FR-003, FR-004, FR-006, research R4): the admin
editor's address, only for people who may edit that page; every refusal is the same 404."""

import pytest
from django.core.cache import cache
from django.test import Client

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from blog.tests.factories import article, blog_site
from courses.tests.factories import course, site

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()  # throttle counts
    yield
    cache.clear()


def signed_in(role: str | None, email: str) -> Client:
    user, _ = make_user(email, staff=role is not None, role=role or roles.ADMIN)
    client = Client()
    client.force_login(user)
    return client


def url(page_id: int) -> str:
    return f"/api/v1/me/pages/{page_id}/edit-link/"


def test_an_admin_gets_the_editor_address_of_any_page():
    site()
    page = course()
    response = signed_in(roles.ADMIN, "admin@x.com").get(url(page.pk))
    assert response.status_code == 200
    assert response.json() == {"edit_url": f"/cms-admin/pages/{page.pk}/edit/"}
    assert "no-store" in response["Cache-Control"]


def test_a_writer_gets_their_own_article_but_not_a_course():
    blog_site()  # builds the site too
    writer_user, _ = make_user("writer@x.com", role=roles.WRITER)
    own = article("Mine", "mine-one", owner=writer_user)
    other_course = course()
    client = Client()
    client.force_login(writer_user)

    assert client.get(url(own.pk)).status_code == 200
    assert client.get(url(other_course.pk)).status_code == 404


@pytest.mark.parametrize("role", [None, roles.FRONT_DESK, roles.STUDENT])
def test_people_without_admin_access_get_404(role):
    site()
    page = course()
    assert signed_in(role, "someone@x.com").get(url(page.pk)).status_code == 404


def test_anonymous_and_unknown_pages_get_404():
    site()
    page = course()
    assert Client().get(url(page.pk)).status_code == 404
    assert signed_in(roles.ADMIN, "admin@x.com").get(url(999999)).status_code == 404


def test_the_answer_is_throttled():
    site()
    page = course()
    client = signed_in(roles.ADMIN, "admin@x.com")
    statuses = [client.get(url(page.pk)).status_code for _ in range(61)]
    assert statuses[:60] == [200] * 60
    assert statuses[60] == 429
