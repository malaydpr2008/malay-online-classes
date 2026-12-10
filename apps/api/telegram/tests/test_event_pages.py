"""022 US1: writing an event, its page and the list (FR-002 to FR-004, FR-009, FR-012)."""

from datetime import timedelta

import pytest
from django.utils import timezone
from wagtail.test.utils.form_data import rich_text

from telegram import fake
from telegram.models import Event, Post
from workspace.periods import KOLKATA

from .groups import ADMIN, GROUP, admin_client, connected, image, make_chat, make_event

pytestmark = pytest.mark.django_db
LIST = "/cms-admin/snippets/telegram/event/"


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)


@pytest.fixture
def admin():
    return admin_client()


def typed(hours: float) -> str:
    """A time as the form has it: India time."""
    return f"{(timezone.now() + timedelta(hours=hours)).astimezone(KOLKATA):%Y-%m-%d %H:%M}"


def form(*chosen, body="<p>Bring questions</p>", **fields):
    return {
        "title": "Doubt session",
        "starts_at": typed(48),
        "ends_at": "",
        "place": "Our centre",
        "link": "",
        "body": rich_text(body),
        "image": "",
        "language": "en",
        "remind_1d": "on",
        "remind_1h": "on",
        "tell_people": "on",
        **fields,
        "targets": [str(chat.pk) for chat in chosen],
    }


def page(client, event: Event) -> str:
    response = client.get(f"/cms-admin/telegram/events/{event.pk}/")
    assert response.status_code == 200
    return response.content.decode()


@pytest.fixture
def act(admin, django_capture_on_commit_callbacks):
    def run(event: Event, action: str, **more) -> str:
        url = f"/cms-admin/telegram/events/{event.pk}/"
        with django_capture_on_commit_callbacks(execute=True):
            assert admin.post(url, {"action": action, **more}).status_code == 302
        event.refresh_from_db()
        return page(admin, event)

    return run


def test_saving_keeps_a_draft_and_shows_it_as_telegram_will(admin):
    chat = make_chat(title="Class 9")
    html = admin.post(
        f"{LIST}add/", form(chat, link="https://example.com/m"), follow=True
    ).content.decode()
    event = Event.objects.get()
    assert event.author is not None
    assert (event.status, event.author.email) == ("draft", ADMIN)
    assert event.targets == [str(chat.pk)]
    for words in (
        "Nothing was sent yet",
        "<b>Doubt session</b>",
        "📍 Our centre",
        "✅ Going",
        "Open the link",
        "Announce it now to 1 chat",
        "Send to me only",
        "A day before",
        "members who said Going or Maybe",
        "Delete this draft",
    ):
        assert words in html, words
    assert fake.calls(GROUP) == []


@pytest.mark.parametrize(
    ("fields", "words"),
    [
        ({"title": ""}, "This field is required."),
        ({"starts_at": typed(-1)}, "This time has passed."),
        ({"ends_at": typed(47)}, "It must end after it starts."),
        ({"place": ""}, "Say where it is, or give a web link below."),
        ({"link": "not a link"}, "Enter a valid URL."),
        ({"body": f"<p>{'a' * 4096}</p>"}, "shorten it by"),
    ],
)
def test_what_is_refused(admin, fields, words):
    html = admin.post(f"{LIST}add/", form(make_chat(), **fields)).content.decode()
    assert words in html and not Event.objects.exists()


def test_with_a_picture_the_text_is_shorter(admin):
    long, picture = f"<p>{'a' * 1000}</p>", image()
    html = admin.post(f"{LIST}add/", form(body=long, image=picture.pk)).content.decode()
    assert "Telegram allows 1,024" in html
    admin.post(f"{LIST}add/", form(body=long))
    assert Event.objects.get().image is None


def test_announce_and_see_the_answers(admin, act):
    event = make_event(make_chat(title="Class 9"), make_chat(GROUP - 1))
    html = act(event, "announce")
    assert event.status == "announced" and "2 of 2 chats" in html
    assert "Announce it now" not in html and "Cancel the event" in html
    user = connected("asha@example.com", 5, full_name="Asha Patel")
    event.answers.create(person="a", user=user, answer="going")
    event.answers.create(person="b", answer="going")
    html = page(admin, event)
    assert "Going: 2" in html and "1 not registered" in html
    assert f'/reports/learners/{user.pk}/">Asha Patel</a>' in html
    assert "already announced" in act(event, "announce")


def test_schedule_and_take_back(act):
    event = make_event(make_chat())
    assert "Choose the day and time" in act(event, "schedule", when="")
    assert "after the event starts" in act(event, "schedule", when="2090-01-01T10:00")
    when = (timezone.now() + timedelta(hours=5)).astimezone(KOLKATA)
    html = act(event, "schedule", when=f"{when:%Y-%m-%dT%H:%M}")
    assert event.status == "scheduled" and f"{when:%Y, %H:%M}" in html
    act(event, "unschedule")
    assert event.status == "draft" and event.announce_at is None


def test_a_scheduled_event_cannot_start_before_it_is_announced(admin):
    event = make_event(make_chat(), status="scheduled")
    Event.objects.update(announce_at=timezone.now() + timedelta(hours=20))
    html = admin.post(f"{LIST}edit/{event.pk}/", form(starts_at=typed(10))).content.decode()
    assert "It is announced only after that." in html


def test_changing_an_announced_event(admin, act, django_capture_on_commit_callbacks):
    event = make_event(make_chat())
    act(event, "announce")
    edit = f"{LIST}edit/{event.pk}/"
    html = admin.get(edit).content.decode()
    assert 'name="targets"' not in html and 'name="image"' not in html
    assert 'name="language"' not in html and 'name="starts_at"' in html
    with django_capture_on_commit_callbacks(execute=True):
        html = admin.post(edit, form(place="Room 2"), follow=True).content.decode()
    assert "Tell everybody about the change" in html and "corrected in every chat" in html
    last = fake.calls(GROUP)[-1]
    assert last["method"] == "editMessageText" and "Room 2" in last["params"]["text"]
    event.refresh_from_db()
    assert event.status == "announced" and len(event.targets) == 1
    before = len(fake.calls(GROUP))
    with django_capture_on_commit_callbacks(execute=True):
        same = form(
            place="Room 2", starts_at=f"{event.starts_at.astimezone(KOLKATA):%Y-%m-%d %H:%M}"
        )
        admin.post(edit, {**same, "tell_people": ""})
    event.refresh_from_db()
    assert not event.tell_people and len(fake.calls(GROUP)) == before
    act(event, "notice")
    assert "✏️ Changed" in fake.texts(GROUP)[-1]


def test_cancel_then_remove_it_from_the_list(admin, act):
    event = make_event(make_chat())
    act(event, "announce")
    kept = admin.post(f"{LIST}delete/{event.pk}/", follow=True).content.decode()
    assert "Cancel it, or delete it everywhere, first." in kept
    html = act(event, "cancel", tell="1")
    assert event.status == "cancelled" and "❌ Cancelled" in html and "Change</a>" not in html
    assert len(Post.objects.filter(part="cancelled")) == 1
    page_of_edit = admin.get(f"{LIST}edit/{event.pk}/")
    assert page_of_edit.status_code == 302
    admin.post(f"{LIST}delete/{event.pk}/")
    assert not Event.objects.exists() and not Post.objects.exists()


def test_delete_everywhere(act):
    event = make_event(make_chat())
    act(event, "announce")
    html = act(event, "delete")
    assert event.status == "deleted" and "Yes, delete it everywhere" not in html
    assert "Remove it from the list" in html


def test_a_chat_that_failed_says_why_and_can_be_tried_again(admin, act):
    event = make_event(make_chat(title="Class 9"), make_chat(GROUP - 1))
    fake.fail_next(GROUP, 400, reason="Bad Request: not enough rights")
    html = act(event, "announce")
    assert "1 of 2 chats" in html and "Class 9: The bot isn" in html
    failed = admin.get("/cms-admin/snippets/telegram/post/?status=failed").content.decode()
    assert "Doubt session: Announcement" in failed
    assert f'href="/cms-admin/telegram/events/{event.pk}/"' in failed
    assert "2 of 2 chats" in act(event, "retry", post=Post.objects.get().pk)


def test_while_it_goes_out_the_page_looks_again(admin, act):
    event = make_event(make_chat())
    act(event, "announce")
    Post.objects.update(status="sending")
    html = page(admin, event)
    assert 'http-equiv="refresh" content="3"' in html and "Cancel the event" not in html
    assert admin.get(f"{LIST}edit/{event.pk}/").status_code == 302


def test_an_event_page_stands_for_its_posts(admin, act):
    event = make_event(make_chat())
    act(event, "announce")
    post = Post.objects.get()
    its_page = f"/cms-admin/telegram/events/{event.pk}/"
    assert admin.get(f"/cms-admin/telegram/posts/{post.pk}/").url == its_page
    assert admin.get(f"/cms-admin/snippets/telegram/post/edit/{post.pk}/").url == its_page
    assert admin.post(f"/cms-admin/telegram/posts/{post.pk}/", {"action": "pin"}).status_code == 404
    posts = admin.get("/cms-admin/snippets/telegram/post/").content.decode()
    assert "Doubt session" not in posts


def test_the_list_and_its_filters(admin):
    make_event(title="Draft one")
    make_event(title="Coming one", status="announced", going=4)
    make_event(title="Past one", status="announced", hours=-2)
    make_event(
        title="Running one",
        status="announced",
        hours=-2,
        ends_at=timezone.now() + timedelta(hours=1),
    )
    make_event(title="Called off", status="cancelled")
    shown = {
        "coming": {"Coming one", "Running one"},
        "drafts": {"Draft one"},
        "over": {"Past one"},
        "cancelled": {"Called off"},
    }
    names = {name for found in shown.values() for name in found}
    for value, wanted in shown.items():
        html = admin.get(LIST, {"show": value}).content.decode()
        assert {name for name in names if name in html} == wanted, value
    html = admin.get(LIST).content.decode()
    assert all(name in html for name in names) and "Over" in html and "data-bulk-action" not in html
    assert "Coming one" in admin.get(LIST, {"q": "Coming"}).content.decode()


def test_unknown_actions(admin):
    event = make_event()
    url = f"/cms-admin/telegram/events/{event.pk}/"
    assert admin.post(url, {"action": "nonsense"}).status_code == 404
    assert admin.post(url, {"action": "retry", "post": "1"}).status_code == 404
