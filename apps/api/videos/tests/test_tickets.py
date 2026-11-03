"""Upload tickets (research R2, contracts/videos-api.md): who may upload, what, for how long."""

import pytest
from django.test import override_settings

from accounts import roles
from cms.tests.factories import staff_client
from videos import tickets

pytestmark = pytest.mark.django_db
URL = "/api/v1/videos/upload-tickets/"
GOOD = {"filename": "Lecture 1.MP4", "size": 2 * 1024**3, "type": "video/mp4"}


def post(client, body=GOOD):
    return client.post(URL, body, content_type="application/json")


def test_editor_with_2fa_gets_a_ticket():
    response = post(staff_client("ed@x.com", roles.CONTENT_EDITOR))
    assert response.status_code == 201, response.content
    body = response.json()
    assert body["endpoint"] == "/uploads/" and body["max_size"] == 5 * 1024**3
    assert body["chunk_size"] == 50 * 1024**2
    claims = tickets.read(body["ticket"])
    assert claims.max_bytes == GOOD["size"] and claims.asset_id is None


@pytest.mark.parametrize("role", [roles.REVIEWER, roles.INSTRUCTOR])
def test_roles_without_add_permission_are_refused(role):
    assert post(staff_client(f"{role[:3].lower()}@x.com", role)).status_code == 403


def test_anonymous_is_refused():
    from django.test import Client

    assert post(Client()).status_code in (401, 403)


def test_staff_without_mfa_this_session_is_refused():
    from django.test import Client

    from accounts.tests.test_admin_2fa import headless_login, make_user

    make_user("nomfa@x.com", role=roles.ADMIN)  # no TOTP enrolled
    client = Client()
    headless_login(client, "nomfa@x.com")
    assert post(client).status_code == 403


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({**GOOD, "size": 5 * 1024**3 + 1}, "too_large"),
        ({**GOOD, "filename": "notes.pdf", "type": "application/pdf"}, "unsupported_type"),
        ({**GOOD, "filename": "clip.avi"}, "unsupported_type"),
    ],
)
def test_refused_files(body, code):
    response = post(staff_client("ed2@x.com", roles.CONTENT_EDITOR), body)
    assert response.status_code == 400 and response.json()["code"] == code


def test_ticket_expires_after_24_hours():
    token = tickets.issue(user_id=1, max_bytes=10)
    with override_settings(VIDEO_UPLOAD_TTL_SECONDS=-1), pytest.raises(tickets.InvalidTicket):
        tickets.read(token)


def test_forged_ticket_is_invalid():
    with pytest.raises(tickets.InvalidTicket):
        tickets.read(tickets.issue(user_id=1, max_bytes=10) + "x")
