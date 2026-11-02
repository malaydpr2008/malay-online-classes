"""SC-005 / FR-001 / FR-004: every /cms-admin/ URL enforces the staff 2FA policy + CMS access."""

import pytest
from django.test import Client

from accounts import roles
from accounts.tests.test_admin_2fa import headless_login, make_user

from .factories import build_site, staff_client

pytestmark = pytest.mark.django_db


def cms_urls(home_id: int) -> list[str]:
    return [
        "/cms-admin/",
        "/cms-admin/pages/",
        f"/cms-admin/pages/{home_id}/",
        f"/cms-admin/pages/{home_id}/edit/",
        f"/cms-admin/pages/{home_id}/history/",
        "/cms-admin/choose-page/",
        "/cms-admin/images/",
        "/cms-admin/images/multiple/add/",
        "/cms-admin/documents/",
        "/cms-admin/snippets/",
        "/cms-admin/snippets/cms/announcement/",
        "/cms-admin/settings/cms/sitesettings/",
        "/cms-admin/workflows/list/",
        "/cms-admin/localize/",
        "/cms-admin/login/",
        "/cms-admin/password_reset/",
        "/cms-admin/account/",
    ]


@pytest.fixture
def home_id():
    return build_site()["home"].pk


def test_anonymous_is_sent_to_web_sign_in(home_id):
    for url in cms_urls(home_id):
        response = Client().get(url)
        assert response.status_code == 302, url
        assert response["Location"].startswith("/auth/login?next="), url


def test_staff_without_totp_is_sent_to_2fa_setup(home_id):
    make_user("nototp@x.com")
    client = Client()
    headless_login(client, "nototp@x.com")
    for url in cms_urls(home_id):
        response = client.get(url)
        assert response["Location"].startswith("/me/security?setup=2fa"), url


def test_password_only_session_must_confirm_a_code(home_id):
    user, _ = make_user("pwonly@x.com", totp=True)
    client = Client()
    client.force_login(user)
    for url in cms_urls(home_id):
        assert "reauth=mfa" in client.get(url)["Location"], url


def test_non_staff_and_staff_without_cms_role_are_forbidden(home_id):
    make_user("learner@x.com", staff=False)
    learner = Client()
    headless_login(learner, "learner@x.com")
    front_desk = staff_client("desk@x.com", roles.FRONT_DESK)
    for url in cms_urls(home_id):
        assert learner.get(url).status_code == 403, url
        assert front_desk.get(url).status_code == 403, url


def test_admin_with_2fa_gets_in(home_id):
    client = staff_client("admin@x.com", roles.ADMIN)
    for url in cms_urls(home_id):
        response = client.get(url)
        if (
            response.status_code == 302
        ):  # e.g. Wagtail's own login/password views bounce signed-in users
            assert not response["Location"].startswith(("/auth/login", "/me/security")), url
        else:
            assert response.status_code in (200, 404), (url, response.status_code)
    assert client.get("/cms-admin/").status_code == 200
    assert client.get(f"/cms-admin/pages/{home_id}/edit/").status_code == 200


@pytest.mark.parametrize(
    "url",
    ["/cms-admin/users/", "/cms-admin/users/add/", "/cms-admin/groups/", "/cms-admin/groups/1/"],
)
def test_user_and_group_management_stays_in_django_admin(url):
    client = staff_client("sa@x.com", roles.SUPER_ADMIN)
    assert client.get(url).status_code == 404
