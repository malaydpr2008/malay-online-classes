"""US3: the head's second step (FR-013)."""

from __future__ import annotations

import logging
import re
from datetime import timedelta
from typing import Any

import pytest
from django.test import Client
from django.utils import timezone

from accounts import roles
from cms.tests.factories import staff_client
from setu import step
from setu.models import Person, StepCode
from telegram import fake
from telegram.models import TelegramAccount

from .conftest import HOME, api, chat_of, inside, make, open_institute

pytestmark = pytest.mark.django_db
CODE, CHECK = f"{HOME}code/", f"{HOME}code/check/"


@pytest.fixture
def ravi():
    return make()


@pytest.fixture
def institute(ravi):
    return open_institute((ravi, ["head"]))


@pytest.fixture
def asks(django_capture_on_commit_callbacks):
    """Presses "Send me a code" and reads it in Telegram."""

    def run(client: Any, user: Any) -> str:
        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(CODE)
        assert response.status_code == 204, response.json()
        found = re.search(r"\b\d{6}\b", fake.texts(chat_of(user))[-1])
        assert found is not None
        return found.group()

    return run


def typed(client: Any, code: str) -> Any:
    return client.post(CHECK, {"code": code}, format="json")


def gate(client: Any, institute: Any) -> str:
    return str(client.get(inside(institute)).json()["gate"])


def test_a_code_opens_the_institute_for_a_week_on_this_device(ravi, institute, asks):
    client = api(ravi, code=False)
    body = client.get(inside(institute)).json()
    assert (body["gate"], body["name"], body["phone"]) == ("code", "Ravi Coaching", None)
    assert client.get(inside(institute, "people/")).json() == {"code": "code"}
    code = asks(client, ravi)
    assert code not in str(StepCode.objects.values().get())
    assert typed(client, f" {code[:3]} {code[3:]} ").status_code == 204
    assert gate(client, institute) == "open"
    assert client.get(inside(institute, "people/")).status_code == 200
    assert gate(api(ravi, code=False), institute) == "code"  # another device
    assert typed(api(ravi, code=False), code).json() == {"code": "expired"}  # used up

    kept = client.session
    until = kept[step.SESSION_KEY]["until"] - timezone.now().timestamp()
    assert timedelta(days=6, hours=23) < timedelta(seconds=until) <= step.LASTS
    kept[step.SESSION_KEY] = {"user": ravi.pk, "until": timezone.now().timestamp() - 1}
    kept.save()
    assert gate(client, institute) == "code"


def test_the_step_belongs_to_one_person(ravi, institute):
    client = api(ravi)
    other = make("Asha")
    Person.objects.create(institute=institute, user=other, roles=["head"])
    client.force_authenticate(other)
    assert gate(client, institute) == "code"


def test_five_wrong_tries_and_ten_minutes(ravi, institute, asks):
    client = api(ravi, code=False)
    code = asks(client, ravi)
    wrong = "000000" if code != "000000" else "111111"
    answers = [typed(client, wrong).json()["code"] for _ in range(5)]
    assert answers == ["wrong"] * 4 + ["expired"]
    assert typed(client, code).json() == {"code": "expired"}
    code = asks(client, ravi)
    StepCode.objects.update(expires_at=timezone.now())
    assert typed(client, code).json() == {"code": "expired"}
    first, second = asks(client, ravi), asks(client, ravi)
    assert first == second or typed(client, first).status_code == 400
    assert typed(client, second).status_code == 204


def test_codes_are_limited(ravi, institute, asks):
    client = api(ravi, code=False)
    for _ in range(6):
        asks(client, ravi)
    assert client.post(CODE).status_code == 429


def test_telegram_first(ravi, institute, asks):
    client = api(ravi)
    TelegramAccount.objects.filter(user=ravi).update(blocked_at=timezone.now())
    assert gate(client, institute) == "telegram"
    assert client.get(inside(institute, "people/")).json() == {"code": "telegram"}
    assert client.post(CODE).json() == {"code": "telegram_missing"}
    # a head whose Telegram isn't there may connect one, though Telegram is for staff only
    TelegramAccount.objects.all().delete()
    assert gate(client, institute) == "telegram"
    link = client.post("/api/v1/me/telegram/code/", {"consent": True}, format="json")
    assert link.status_code == 201


def test_the_code_comes_although_updates_are_off(ravi, institute, asks, caplog):
    TelegramAccount.objects.filter(user=ravi).update(updates_off_at=timezone.now())
    with caplog.at_level(logging.DEBUG):
        code = asks(api(ravi, code=False), ravi)
    assert code not in caplog.text


def test_only_heads_get_codes(institute):
    assert api(make()).post(CODE).status_code == 404
    assert typed(api(make()), "123456").status_code == 404


def test_our_staffs_two_step_sign_in_counts():
    client: Client = staff_client("owner@example.com", roles.SUPER_ADMIN)
    from accounts.models import User

    owner = User.objects.get(email="owner@example.com")
    TelegramAccount.objects.create(user=owner, tg_user_id=42, first_name="Malay")
    institute = open_institute((owner, ["head"]))
    assert gate(client, institute) == "open"


def test_signing_out_ends_it(ravi, institute):
    client = Client()
    client.force_login(ravi)
    session = client.session
    until = (timezone.now() + step.LASTS).timestamp()
    session[step.SESSION_KEY] = {"user": ravi.pk, "until": until}
    session.save()
    assert gate(client, institute) == "open"
    client.logout()
    client.force_login(ravi)
    assert gate(client, institute) == "code"
