"""US5 (DPDP): consent history, "download my data" and account deletion with a grace period."""

import datetime as dt
import json
from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.totp.internal.auth import TOTP, generate_totp_secret
from django.contrib.auth.models import Group
from django.core import mail
from django.template import Context, Template
from django.utils import timezone, translation
from rest_framework.test import APIClient

from accounts import privacy, roles
from accounts.models import AuthEvent, ConsentRecord, DataExport, User

from .conftest import BROWSER

pytestmark = pytest.mark.django_db
PASSWORD = "Strong-pass-2026"


def make_user(email: str = "me@x.com") -> User:
    user = User.objects.create_user(email=email, password=PASSWORD, full_name="Asha Verma")
    EmailAddress.objects.create(user=user, email=email, verified=True, primary=True)
    ConsentRecord.objects.create(
        user=user,
        purpose="account",
        terms_version="0.1",
        privacy_version="0.1",
        source="email_signup",
    )
    return user


def signed_in(user: User) -> APIClient:
    client = APIClient()
    client.force_login(user)
    return client


def password_session(user: User, *, reauth: bool) -> APIClient:
    """A real allauth session (optionally with a fresh password confirmation)."""
    client = APIClient()
    login = {"email": user.email, "password": PASSWORD}
    assert client.post(f"{BROWSER}/auth/login", login, format="json").status_code == 200
    if reauth:
        body = {"password": PASSWORD}
        assert client.post(f"{BROWSER}/auth/reauthenticate", body, format="json").status_code == 200
    return client


# ── consent history ─────────────────────────────────────────────────────────────────────────


def test_consent_history_lists_only_my_records():
    me, other = make_user(), make_user("other@x.com")
    response = signed_in(me).get("/api/v1/me/consents/")
    assert response.status_code == 200
    assert [r["source"] for r in response.json()] == ["email_signup"]
    assert ConsentRecord.objects.filter(user=other).exists()


def test_privacy_endpoints_need_sign_in():
    client = APIClient()
    assert client.get("/api/v1/me/consents/").status_code == 401
    assert client.post("/api/v1/me/export/").status_code == 401
    assert client.post("/api/v1/me/deletion/").status_code == 401


# ── data export ─────────────────────────────────────────────────────────────────────────────


def request_export(client: APIClient, capture) -> dict:
    with capture(execute=True):  # the build task is queued on commit (eager in tests)
        response = client.post("/api/v1/me/export/")
    assert response.status_code == 202, response.content
    return response.json()


def test_export_lifecycle_and_contents(django_capture_on_commit_callbacks):
    user = make_user()
    secret = generate_totp_secret()
    TOTP.activate(user, secret)
    client = signed_in(user)

    created = request_export(client, django_capture_on_commit_callbacks)
    assert created["status"] == "pending" and created["download_url"] is None

    detail = client.get(f"/api/v1/me/export/{created['id']}/").json()
    assert detail["status"] == "ready"
    assert detail["download_url"] == f"/api/v1/me/export/{created['id']}/download/"

    download = client.get(detail["download_url"])
    assert download.status_code == 200
    assert download["Content-Type"] == "application/json"
    assert "attachment" in download["Content-Disposition"]
    raw = b"".join(download.streaming_content).decode()  # type: ignore[attr-defined]
    data = json.loads(raw)
    assert data["profile"]["email"] == "me@x.com"
    assert data["consents"][0]["terms_version"] == "0.1"
    assert data["two_step_verification"]["methods"] == ["totp"]
    # no secrets: password hash, TOTP key
    assert user.password not in raw and secret not in raw and "pbkdf2" not in raw


def test_exports_are_owner_only(django_capture_on_commit_callbacks):
    created = request_export(signed_in(make_user()), django_capture_on_commit_callbacks)
    intruder = signed_in(make_user("intruder@x.com"))
    assert intruder.get(f"/api/v1/me/export/{created['id']}/").status_code == 404
    assert intruder.get(f"/api/v1/me/export/{created['id']}/download/").status_code == 404


def test_expired_exports_404_and_are_purged(django_capture_on_commit_callbacks):
    client = signed_in(make_user())
    created = request_export(client, django_capture_on_commit_callbacks)
    export = DataExport.objects.get(pk=created["id"])
    storage, name = export.file.storage, str(export.file.name)
    assert storage.exists(name)

    DataExport.objects.filter(pk=export.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
    assert client.get(f"/api/v1/me/export/{export.pk}/download/").status_code == 404
    assert client.get(f"/api/v1/me/export/{export.pk}/").json()["download_url"] is None

    assert privacy.purge_expired_exports() == 1
    assert not DataExport.objects.filter(pk=export.pk).exists()
    assert not storage.exists(name)


def test_three_exports_per_day(django_capture_on_commit_callbacks):
    client = signed_in(make_user())
    for _ in range(3):
        request_export(client, django_capture_on_commit_callbacks)
    assert client.post("/api/v1/me/export/").status_code == 429


# ── deletion ────────────────────────────────────────────────────────────────────────────────


def test_deletion_requires_a_fresh_confirmation():
    user = make_user()
    response = password_session(user, reauth=False).post("/api/v1/me/deletion/")
    assert response.status_code == 403
    assert response.json()["code"] == "reauthentication_required"
    user.refresh_from_db()
    assert user.is_active


def test_deletion_deactivates_emails_and_signs_out():
    user = make_user()
    client = password_session(user, reauth=True)
    mail.outbox.clear()

    response = client.post("/api/v1/me/deletion/")
    assert response.status_code == 202, response.content

    user.refresh_from_db()
    assert not user.is_active
    assert user.deletion_scheduled_for is not None
    days = (user.deletion_scheduled_for - timezone.now()).days
    assert 29 <= days <= 30
    assert AuthEvent.objects.filter(event="deletion_requested", actor=user).exists()
    assert [m.to for m in mail.outbox] == [[user.email]]
    assert "deleted" in mail.outbox[0].body
    assert client.get("/api/v1/me/").status_code == 401  # this session ended


def test_deletion_email_names_the_indian_date(monkeypatch):
    # 20:00 UTC is 01:30 the next day in India: the email must name the Indian day, not the UTC one
    user = make_user()
    client = password_session(user, reauth=True)
    mail.outbox.clear()
    soon = timezone.now() + timedelta(days=31)
    target = soon.astimezone(dt.UTC).replace(hour=20, minute=0, second=30, microsecond=0)
    monkeypatch.setattr(privacy, "deletion_grace", lambda: target - timezone.now())

    assert client.post("/api/v1/me/deletion/").status_code == 202

    def shown(day: dt.date) -> str:
        with translation.override("en"):
            return Template("{{ d }}").render(Context({"d": day}))

    indian_day = target.astimezone(ZoneInfo("Asia/Kolkata")).date()
    assert indian_day == target.date() + timedelta(days=1)
    assert shown(indian_day) in mail.outbox[0].subject
    assert shown(target.date()) not in mail.outbox[0].subject


def test_staff_cannot_self_delete():
    user = make_user()
    user.groups.add(Group.objects.get(name=roles.TEACHER))
    response = password_session(user, reauth=True).post("/api/v1/me/deletion/")
    assert response.status_code == 409
    user.refresh_from_db()
    assert user.is_active


def test_signing_in_during_the_grace_period_cancels_deletion():
    user = make_user()
    password_session(user, reauth=True).post("/api/v1/me/deletion/")
    mail.outbox.clear()

    password_session(user, reauth=False)  # a normal sign-in

    user.refresh_from_db()
    assert user.is_active and user.deletion_scheduled_for is None
    assert AuthEvent.objects.filter(event="deletion_cancelled", actor=user).exists()
    assert len(mail.outbox) == 1


def test_purge_after_grace_removes_the_user_and_pseudonymises_the_audit_trail():
    user = make_user()
    AuthEvent.objects.create(event="login_failed", actor=user, actor_label=user.email)
    user.is_active = False
    user.deletion_scheduled_for = timezone.now() - timedelta(minutes=1)
    user.save()
    keep = make_user("stays@x.com")
    pk = user.pk

    assert privacy.purge_deleted_accounts() == 1

    assert not User.objects.filter(pk=pk).exists()
    assert User.objects.filter(pk=keep.pk).exists()
    assert not AuthEvent.objects.filter(actor_label="me@x.com").exists()
    assert AuthEvent.objects.filter(actor_label=f"deleted-user-{pk}", event="login_failed").exists()
    assert AuthEvent.objects.filter(event="deletion_completed").exists()
    assert not ConsentRecord.objects.filter(user_id=pk).exists()


def test_purge_skips_accounts_still_in_their_grace_period():
    user = make_user()
    user.is_active = False
    user.deletion_scheduled_for = timezone.now() + timedelta(days=3)
    user.save()
    assert privacy.purge_deleted_accounts() == 0
    assert User.objects.filter(pk=user.pk).exists()


# ── never-verified sign-ups ─────────────────────────────────────────────────────────────────


def test_unverified_sign_ups_are_removed_after_7_days():
    old = timezone.now() - timedelta(days=8)

    def joined(email: str, *, verified: bool | None, **extra: object) -> User:
        user = User.objects.create_user(email=email, password=PASSWORD, **extra)
        User.objects.filter(pk=user.pk).update(date_joined=old)
        if verified is not None:
            EmailAddress.objects.create(user=user, email=email, verified=verified, primary=True)
        return user

    stale = joined("stale@x.com", verified=False)
    keep = [
        joined("verified@x.com", verified=True),
        joined("staff@x.com", verified=None, is_staff=True),  # e.g. createsuperuser
        joined("used@x.com", verified=False, last_login=old),
    ]
    teacher = joined("teacher@x.com", verified=False)
    teacher.groups.add(Group.objects.get(name=roles.TEACHER))
    recent = User.objects.create_user(email="new@x.com", password=PASSWORD)
    EmailAddress.objects.create(user=recent, email=recent.email, verified=False, primary=True)

    assert privacy.purge_unverified_accounts() == 1
    assert not User.objects.filter(pk=stale.pk).exists()
    assert User.objects.filter(pk__in=[u.pk for u in [*keep, teacher, recent]]).count() == 5
