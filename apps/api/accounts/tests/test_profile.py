"""US3: /api/v1/me/ profile and avatar (contracts/me-api.openapi.yaml)."""

import io

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from accounts import roles

User = get_user_model()
pytestmark = pytest.mark.django_db
ME = "/api/v1/me/"
AVATAR = "/api/v1/me/avatar/"


@pytest.fixture
def user():
    return User.objects.create_user(
        email="p@x.com", password="Strong-pass-2026", full_name="Priya Shah"
    )


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


def image(fmt="PNG", size=(600, 400), name="a.png", pad_bytes=0):
    buf = io.BytesIO()
    Image.new("RGB", size, (200, 120, 40)).save(buf, fmt)
    data = buf.getvalue() + b"\0" * pad_bytes
    return SimpleUploadedFile(name, data, content_type=f"image/{fmt.lower()}")


def test_anonymous_gets_401():
    assert APIClient().get(ME).status_code == 401


def test_get_returns_contract_shape(client, user):
    from django.contrib.auth.models import Group

    user.groups.add(Group.objects.get(name=roles.STUDENT))
    body = client.get(ME).json()
    assert set(body) == {
        "id",
        "email",
        "email_verified",
        "full_name",
        "phone",
        "preferred_language",
        "avatar_url",
        "has_usable_password",
        "mfa_enabled",
        "roles",
        "is_staff",
        "date_joined",
        # slice 019
        "bio",
        "phone_prompt_later",
        "details_note_dismissed",
        # slice 020
        "phone_verified",
        "telegram_available",
        # slice 024
        "setu_available",
    }
    assert body["email"] == "p@x.com" and body["full_name"] == "Priya Shah"
    assert body["roles"] == ["Student"] and body["is_staff"] is False
    assert body["avatar_url"] is None and body["has_usable_password"] is True


def test_patch_updates_profile(client, user):
    response = client.patch(
        ME,
        {"full_name": "Priya S.", "phone": "+919876543210", "preferred_language": "hi"},
        format="json",
    )
    assert response.status_code == 200
    user.refresh_from_db()
    assert (user.full_name, user.phone, user.preferred_language) == (
        "Priya S.",
        "+919876543210",
        "hi",
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"phone": "12345"},  # Indian-style numbers are accepted since slice 019 (test_phones.py)
        {"preferred_language": "fr"},
        {"full_name": ""},
        {"full_name": "x" * 151},
    ],
)
def test_patch_validates(client, payload):
    response = client.patch(ME, payload, format="json")
    assert response.status_code == 400
    assert set(response.json()) == set(payload)


def test_email_and_roles_are_read_only(client, user):
    client.patch(ME, {"email": "evil@x.com", "roles": ["Admin"], "is_staff": True}, format="json")
    user.refresh_from_db()
    assert user.email == "p@x.com" and not user.is_staff


def test_session_writes_require_csrf(user):
    c = APIClient(enforce_csrf_checks=True)
    c.login(email="p@x.com", password="Strong-pass-2026")
    assert c.patch(ME, {"full_name": "No CSRF"}, format="json").status_code == 403


def test_app_session_token_authenticates():
    """FR-006: the future mobile app uses allauth's app client + X-Session-Token on our API."""
    User.objects.create_user(email="app@x.com", password="Strong-pass-2026")
    from allauth.account.models import EmailAddress

    EmailAddress.objects.create(
        user=User.objects.get(email="app@x.com"), email="app@x.com", verified=True, primary=True
    )
    c = APIClient()
    login = c.post(
        "/_allauth/app/v1/auth/login",
        {"email": "app@x.com", "password": "Strong-pass-2026"},
        format="json",
    )
    token = login.json()["meta"]["session_token"]
    response = APIClient().get(ME, HTTP_X_SESSION_TOKEN=token)
    assert response.status_code == 200 and response.json()["email"] == "app@x.com"


# ── avatar ───────────────────────────────────────────────────────────────────────────────


def test_avatar_upload_is_cropped_square_webp(client, user, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    response = client.put(AVATAR, {"file": image()}, format="multipart")
    assert response.status_code == 200
    user.refresh_from_db()
    assert user.avatar.name.startswith("avatars/") and user.avatar.name.endswith(".webp")
    with Image.open(user.avatar.path) as stored:
        assert stored.format == "WEBP" and stored.size == (256, 256)
    assert response.json()["avatar_url"].endswith(".webp")


@pytest.mark.parametrize("fmt", ["JPEG", "WEBP"])
def test_avatar_accepts_jpeg_and_webp(client, settings, tmp_path, fmt):
    settings.MEDIA_ROOT = tmp_path
    assert (
        client.put(
            AVATAR, {"file": image(fmt, name=f"a.{fmt.lower()}")}, format="multipart"
        ).status_code
        == 200
    )


def test_avatar_rejects_large_files(client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    response = client.put(AVATAR, {"file": image(pad_bytes=2 * 1024 * 1024)}, format="multipart")
    assert response.status_code == 413


def test_avatar_rejects_non_images_and_huge_dimensions(client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    text = SimpleUploadedFile("a.txt", b"hello", content_type="text/plain")
    assert client.put(AVATAR, {"file": text}, format="multipart").status_code == 400
    assert (
        client.put(AVATAR, {"file": image(size=(4100, 10))}, format="multipart").status_code == 400
    )


def test_avatar_delete_removes_file(client, user, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    client.put(AVATAR, {"file": image()}, format="multipart")
    user.refresh_from_db()
    path = user.avatar.path
    assert client.delete(AVATAR).status_code == 204
    user.refresh_from_db()
    assert not user.avatar
    import os

    assert not os.path.exists(path)
