"""US3: Settings → Telegram (FR-022)."""

import pytest
from auditlog.models import LogEntry
from django.contrib.auth import get_user_model
from django.core.management import call_command

from accounts import roles
from cms.tests.factories import staff_client
from telegram import fake
from telegram.models import TelegramSettings

from .conftest import CHAT, link, make

pytestmark = pytest.mark.django_db
URL = "/cms-admin/telegram/"
ADMIN = "admin@example.com"


@pytest.fixture
def admin():
    return staff_client(ADMIN, roles.ADMIN)


def page(client) -> str:
    response = client.get(URL)
    assert response.status_code == 200
    return response.content.decode()


def test_admins_only(admin):
    assert "@MalayOnlineClassesBot" in page(admin)
    for role in (roles.CONTENT_EDITOR, roles.REVIEWER):
        other = staff_client(f"{role[:3].lower()}@example.com", role)
        assert other.get(URL).status_code in (302, 403)
        assert other.post(URL, {"action": "switch", "open": "1"}).status_code in (302, 403)
    assert not TelegramSettings.objects.filter(open_to_members=True).exists()


def test_it_says_whether_the_bot_receives_messages(admin):
    assert "registered yet" in page(admin)
    call_command("telegram_setup")
    assert "registered yet" not in page(admin)


def test_an_unreachable_telegram_shows_a_problem_not_an_error(admin):
    fake.fail_next(fake.NO_CHAT, 502)
    assert "be reached right now" in page(admin)
    fake.fail_next(fake.NO_CHAT, 401)
    assert "refused the bot" in page(admin)


def test_without_a_token_it_says_what_is_missing(admin, settings):
    settings.TELEGRAM_BOT_TOKEN = ""
    assert "TELEGRAM_BOT_TOKEN" in page(admin)


def test_the_switch_opens_telegram_and_is_logged(admin):
    admin.post(URL, {"action": "switch", "open": "1"})
    assert TelegramSettings.load().open_to_members is True
    entry = LogEntry.objects.get_for_model(TelegramSettings).first()
    assert entry is not None and entry.actor.email == ADMIN
    admin.post(URL, {"action": "switch", "open": "0"})
    assert TelegramSettings.load().open_to_members is False


def test_the_counts(admin, member):
    link(member)
    quiet = make("quiet@example.com")
    link(quiet, chat=CHAT + 1)
    quiet.telegram.refresh_from_db()
    quiet.telegram.updates_off_at = quiet.telegram.linked_at
    quiet.telegram.save()
    html = page(admin)
    assert "<dt>Connected</dt><dd>2</dd>" in html
    assert "<dt>Updates turned off</dt><dd>1</dd>" in html


def test_the_test_message_obeys_stop(admin, django_capture_on_commit_callbacks):
    user = get_user_model().objects.get(email=ADMIN)
    link(user)
    with django_capture_on_commit_callbacks(execute=True):
        admin.post(URL, {"action": "test"})
    assert len(fake.texts(CHAT)) == 1
    user.telegram.refresh_from_db()
    user.telegram.updates_off_at = user.telegram.linked_at
    user.telegram.save()
    with django_capture_on_commit_callbacks(execute=True):
        answer = admin.post(URL, {"action": "test"}, follow=True)
    assert "Nothing was sent" in answer.content.decode()
    assert len(fake.texts(CHAT)) == 1
