"""US3: nobody without a token, staff first, then everyone (FR-003)."""

import pytest

from accounts import roles
from telegram.models import TelegramSettings

from .conftest import CODE, STATE, api, link, make

pytestmark = pytest.mark.django_db


def staff():
    from django.contrib.auth.models import Group

    user = make("staff@example.com")
    user.groups.add(Group.objects.get(name=roles.CONTENT_EDITOR))
    user.refresh_from_db()
    assert user.is_staff
    return user


def sees(user) -> tuple[bool, int, int]:
    client = api(user)
    return (
        client.get("/api/v1/me/").json()["telegram_available"],
        client.get(STATE).status_code,
        client.post(CODE, {"consent": True}, format="json").status_code,
    )


def test_staff_only_until_it_is_opened():
    ordinary, colleague = make(), staff()
    assert sees(ordinary) == (False, 404, 404)
    assert sees(colleague) == (True, 200, 201)
    TelegramSettings.objects.update_or_create(defaults={"open_to_members": True})
    assert sees(ordinary) == (True, 200, 201)


def test_nobody_without_a_token(settings):
    settings.TELEGRAM_BOT_TOKEN = ""
    TelegramSettings.objects.update_or_create(defaults={"open_to_members": True})
    assert sees(make()) == (False, 404, 404)
    assert sees(staff()) == (False, 404, 404)


def test_a_connected_member_can_still_leave_after_it_is_closed(member):
    link(member)
    TelegramSettings.objects.update(open_to_members=False)
    client = api(member)
    assert client.get(STATE).json()["connected"] is True
    assert client.patch(STATE, {"updates": False}, format="json").status_code == 200
    assert client.delete(STATE).status_code == 204
    assert client.get(STATE).status_code == 404
