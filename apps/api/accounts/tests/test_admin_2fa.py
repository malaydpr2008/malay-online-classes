"""SC-003: every admin URL requires active staff + TOTP enrolled + MFA used in this session."""

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.totp.internal.auth import TOTP, generate_totp_secret
from django.contrib import admin
from django.contrib.auth.models import Group
from django.test import Client, RequestFactory
from django.urls import reverse

from accounts import roles
from accounts.models import User
from accounts.tests.totp import fresh_code

from .conftest import BROWSER

pytestmark = pytest.mark.django_db
PASSWORD = "Strong-pass-2026"


def admin_urls() -> list[str]:
    """Every parameter-free URL the admin site serves (index, app indexes, changelists, add)."""
    urls = [reverse("admin:index"), reverse("admin:password_change"), reverse("admin:logout")]
    for model in admin.site._registry:
        opts = model._meta
        urls.append(reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist"))
        urls.append(reverse(f"admin:{opts.app_label}_{opts.model_name}_add"))
        urls.append(reverse("admin:app_list", kwargs={"app_label": opts.app_label}))
    return sorted(set(urls))


def read_only_add_urls() -> set[str]:
    """Add pages of append-only models (audit trails): past the 2FA gate they answer 403."""
    request = RequestFactory().get("/admin/")
    request.user = User(is_superuser=True, is_staff=True, is_active=True)
    return {
        reverse(f"admin:{m._meta.app_label}_{m._meta.model_name}_add")
        for m, model_admin in admin.site._registry.items()
        if not model_admin.has_add_permission(request)
    }


def make_user(
    email: str, *, staff: bool = True, totp: bool = False, role: str = roles.ADMIN
) -> tuple[User, str | None]:
    user = User.objects.create_user(email=email, password=PASSWORD)
    EmailAddress.objects.create(user=user, email=email, verified=True, primary=True)
    if staff:
        user.groups.add(Group.objects.get(name=role))
    secret = None
    if totp:
        secret = generate_totp_secret()
        TOTP.activate(user, secret)
    return user, secret


def headless_login(client: Client, email: str, secret: str | None = None) -> None:
    response = client.post(
        f"{BROWSER}/auth/login",
        {"email": email, "password": PASSWORD},
        content_type="application/json",
    )
    if secret:
        assert response.status_code == 401  # mfa_authenticate pending
        response = client.post(
            f"{BROWSER}/auth/2fa/authenticate",
            {"code": fresh_code(secret)},
            content_type="application/json",
        )
    assert response.status_code == 200, response.content[:300]


URLS = admin_urls()


def test_admin_has_many_urls_to_protect():
    assert len(URLS) >= 10


@pytest.mark.parametrize("url", URLS)
def test_anonymous_is_sent_to_web_sign_in(url):
    response = Client().get(url)
    assert response.status_code == 302
    assert response["Location"].startswith("/auth/login?")


@pytest.mark.parametrize("url", URLS)
def test_staff_without_totp_is_sent_to_2fa_setup(url):
    make_user("nototp@x.com")
    client = Client()
    headless_login(client, "nototp@x.com")
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"].startswith("/me/security?setup=2fa")


@pytest.mark.parametrize("url", URLS)
def test_staff_with_totp_but_password_only_session_must_reauth(url):
    user, _ = make_user("pwonly@x.com", totp=True)
    client = Client()
    client.force_login(user)  # a session without an MFA authentication record
    response = client.get(url)
    assert response.status_code == 302
    assert "reauth=mfa" in response["Location"]


@pytest.mark.parametrize("url", URLS)
def test_fully_authenticated_staff_gets_in(url):
    # a Super Admin so Django's per-model permissions don't hide pages; the 2FA gate is under test
    _, secret = make_user("ok@x.com", totp=True, role=roles.SUPER_ADMIN)
    client = Client()
    headless_login(client, "ok@x.com", secret)
    response = client.get(url)
    expected = 200
    if url == reverse("admin:logout"):
        expected = 405  # Django 5: logout is POST-only
    elif url in read_only_add_urls():
        expected = 403
    assert response.status_code == expected


@pytest.mark.parametrize("url", URLS)
def test_non_staff_is_forbidden(url):
    make_user("learner@x.com", staff=False)
    client = Client()
    headless_login(client, "learner@x.com")
    assert client.get(url).status_code == 403


def test_mfa_reauthentication_opens_the_admin():
    """/auth/login?reauth=mfa: a signed-in staff user confirms a code, then the admin opens."""
    user, secret = make_user("reauth@x.com", totp=True)
    assert secret
    client = Client()
    client.force_login(user)
    assert client.get("/admin/").status_code == 302
    response = client.post(
        f"{BROWSER}/auth/2fa/reauthenticate",
        {"code": fresh_code(secret)},
        content_type="application/json",
    )
    assert response.status_code == 200, response.content[:300]
    assert client.get("/admin/").status_code == 200


def test_activating_totp_counts_as_mfa_for_the_session(django_capture_on_commit_callbacks):
    """Staff sent to set up 2FA can open the admin right after confirming their first code."""
    make_user("fresh@x.com")
    client = Client()
    headless_login(client, "fresh@x.com")
    assert client.get("/admin/")["Location"].startswith("/me/security?setup=2fa")
    reauth = {"password": PASSWORD}
    client.post(f"{BROWSER}/auth/reauthenticate", reauth, content_type="application/json")
    secret = client.get(f"{BROWSER}/account/authenticators/totp").json()["meta"]["secret"]
    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(
            f"{BROWSER}/account/authenticators/totp",
            {"code": fresh_code(secret)},
            content_type="application/json",
        )
    assert response.status_code == 200
    assert client.get("/admin/").status_code == 200
