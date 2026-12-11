"""021 FR-001, FR-002, FR-022: the Telegram menu is for Super Admin and Admin, with a bot."""

import pytest

from accounts import roles
from cms.tests.factories import staff_client
from telegram.models import JoinRequest

from .groups import admin_client, connected, make_chat, make_event, make_post, make_text

pytestmark = pytest.mark.django_db
POSTS = "/cms-admin/snippets/telegram/post/"
EVENTS = "/cms-admin/snippets/telegram/event/"
TEXTS = "/cms-admin/snippets/telegram/savedtext/"
OTHERS = [roles.CONTENT_EDITOR, roles.REVIEWER, roles.WRITER]


def urls() -> list[str]:
    chat = make_chat()
    post, message = make_post(chat), make_post(to="members")
    event, text = make_event(chat), make_text()
    return [
        POSTS,
        f"{POSTS}add/",
        f"{POSTS}edit/{post.pk}/",
        f"{POSTS}delete/{post.pk}/",
        "/cms-admin/telegram/chats/",
        f"/cms-admin/telegram/chats/{chat.pk}/",
        "/cms-admin/telegram/requests/",
        "/cms-admin/telegram/automatic/",  # slice 023
        f"/cms-admin/telegram/posts/{post.pk}/",
        # slice 022
        "/cms-admin/telegram/messages/",
        f"{POSTS}add/?to=members",
        f"{POSTS}edit/{message.pk}/",
        f"{POSTS}delete/{message.pk}/",
        f"/cms-admin/telegram/posts/{message.pk}/",
        EVENTS,
        f"{EVENTS}add/",
        f"{EVENTS}edit/{event.pk}/",
        f"{EVENTS}delete/{event.pk}/",
        f"/cms-admin/telegram/events/{event.pk}/",
        TEXTS,
        f"{TEXTS}add/",
        f"{TEXTS}edit/{text.pk}/",
        f"{TEXTS}delete/{text.pk}/",
    ]


@pytest.mark.parametrize("role", [roles.ADMIN, roles.SUPER_ADMIN])
def test_admins_open_every_page(role):
    client = staff_client("a@example.com", role)
    assert [url for url in urls() if client.get(url).status_code != 200] == []


@pytest.mark.parametrize("role", OTHERS)
def test_nobody_else_sees_or_opens_it(role):
    client = staff_client("o@example.com", role)
    for url in urls():
        assert client.get(url).status_code in (302, 403), url
    home = client.get("/cms-admin/").content.decode()
    assert "/cms-admin/telegram/" not in home and POSTS not in home


def test_without_a_bot_nothing_is_there(settings):
    client = admin_client()
    pages = urls()
    assert "/cms-admin/telegram/chats/" in client.get("/cms-admin/").content.decode()
    settings.TELEGRAM_BOT_TOKEN = ""
    for url in pages:
        assert client.get(url).status_code in (302, 403, 404), url
    assert "/cms-admin/telegram/chats/" not in client.get("/cms-admin/").content.decode()


def test_waiting_work_is_on_the_dashboard():
    client = admin_client()
    home = client.get("/cms-admin/").content.decode()
    assert "Telegram join requests" not in home and "New Telegram post" in home
    chat, user = make_chat(), connected("m@example.com", 5)
    JoinRequest.objects.create(chat=chat, user=user)
    post = make_post(chat, status="failed")
    home = client.get("/cms-admin/").content.decode()
    assert "Telegram join requests" in home and "Telegram posts that failed" in home
    client.post(f"/cms-admin/telegram/posts/{post.pk}/", {"action": "seen"})
    assert "Telegram posts that failed" not in client.get("/cms-admin/").content.decode()


def test_every_step_is_reached_by_buttons():
    """022 FR-002: from the menu to a list, from each row to its page, and back."""
    client, chat = admin_client(), make_chat()
    post, message = make_post(chat), make_post(to="members")
    event, text = make_event(chat), make_text()

    def page(url: str) -> str:
        return client.get(url).content.decode()

    home = page("/cms-admin/")
    messages = "/cms-admin/telegram/messages/"
    for url in (POSTS, messages, EVENTS, TEXTS, "/cms-admin/telegram/chats/"):
        assert f'"{url}"' in home, url  # the menu is JSON in the page
    rows = (
        (POSTS, f"/cms-admin/telegram/posts/{post.pk}/", "Send or schedule", f"{POSTS}add/"),
        (
            messages,
            f"/cms-admin/telegram/posts/{message.pk}/",
            "Send or schedule",
            f"{POSTS}add/?to=members",
        ),
        (
            EVENTS,
            f"/cms-admin/telegram/events/{event.pk}/",
            "Announce or schedule",
            f"{EVENTS}add/",
        ),
    )
    for listing, its_page, step, add in rows:
        html = page(listing)
        assert f'class="button button-small" href="{its_page}">{step}<' in html, listing
        assert f'href="{add}"' in html, listing
        html = page(its_page)
        assert f'href="{listing}"' in html and f'href="{add}"' in html, its_page
    html = page(TEXTS)
    assert f'href="{POSTS}add/?text={text.pk}">Write a post with it' in html
    assert f'href="{POSTS}add/?to=members&amp;text={text.pk}">Message members with it' in html
