"""021 US1: writing a post, its page, and what the form refuses (FR-013, FR-014)."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from wagtail.test.utils.form_data import inline_formset, nested_form_data, rich_text

from telegram import fake, post_admin
from telegram.models import Post, TelegramAccount

from .groups import ADMIN, GROUP, STAFF_CHAT, admin_client, image, make_chat, make_post, make_topic

pytestmark = pytest.mark.django_db
LIST = "/cms-admin/snippets/telegram/post/"


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)


@pytest.fixture
def admin():
    return admin_client()


def form(*chosen, body="<p>Hello</p>", photos=(), buttons=(), **fields):
    data = nested_form_data(
        {
            "kind": "text",
            "body": rich_text(body),
            "document": "",
            "question": "",
            "options": "",
            "correct": "",
            "explanation": "",
            "photos": inline_formset([{"image": photo.pk} for photo in photos]),
            "buttons": inline_formset([{"label": a, "url": b} for a, b in buttons]),
            **fields,
        }
    )
    return {**data, "targets": [str(key) for key in chosen]}


def add(client, *chosen, **fields) -> str:
    return client.post(f"{LIST}add/", form(*chosen, **fields), follow=True).content.decode()


def test_saving_keeps_a_draft_and_shows_it_as_telegram_will(admin):
    chat = make_chat(title="Class 9")
    html = add(admin, chat.pk, body="<p>Hello <b>all</b></p>", buttons=[("Open", "https://a.in/x")])
    post = Post.objects.get()
    assert (post.status, post.targets, post.author.email) == ("draft", [str(chat.pk)], ADMIN)
    assert "Nothing was sent yet" in html and "Hello <b>all</b>" in html and "Class 9" in html
    assert 'href="https://a.in/x"' in html
    assert fake.calls(GROUP) == []


def test_the_form_says_where_the_send_buttons_are(admin):
    button = '<em data-w-progress-target="label">Save and go to sending</em>'
    html = admin.get(f"{LIST}add/").content.decode()
    assert button in html and "Saving sends nothing" in html
    draft, sent = make_post(), make_post(status="sent")
    assert button in admin.get(f"{LIST}edit/{draft.pk}/").content.decode()
    html = admin.get(f"{LIST}edit/{sent.pk}/").content.decode()
    assert button not in html and "Saving sends nothing" not in html
    assert '<em data-w-progress-target="label">Save</em>' in html
    assert (
        "to sending" not in admin.get("/cms-admin/snippets/blog/blogcategory/add/").content.decode()
    )


def test_only_chats_where_the_bot_may_post_are_offered(admin):
    forum = make_chat(title="Forum", is_forum=True)
    open_topic, closed = make_topic(forum), make_topic(forum, "Old", 78)
    closed.closed = True
    closed.save()
    make_chat(GROUP - 1, title="Quiet channel", kind="channel", rights=[])
    make_chat(GROUP - 2, title="Gone group", removed_at=timezone.now())
    html = admin.get(f"{LIST}add/").content.decode()
    assert f'value="{forum.pk}"' in html and f'value="{forum.pk}:{open_topic.pk}"' in html
    for words in ("Forum: Old", "Quiet channel", "Gone group"):
        assert words not in html
    add(admin, 999_999)
    assert not Post.objects.exists()


@pytest.mark.parametrize(
    ("fields", "words"),
    [
        ({"body": "<p></p>"}, "Write the text."),
        ({"body": f"<p>{'a' * 4097}</p>"}, "shorten it by 1."),
        ({"kind": "photos"}, "Add at least one photo"),
        ({"kind": "document"}, "Choose the document."),
        ({"kind": "poll", "question": "", "options": "a\nb"}, "Write the question."),
        ({"kind": "poll", "question": "?", "options": "a"}, "Write 2 to 12 answers"),
        ({"kind": "poll", "question": "?", "options": "a\na"}, "Two answers are the same."),
        ({"kind": "poll", "question": "?", "options": f"a\n{'b' * 101}"}, "up to 100 characters"),
        ({"kind": "quiz", "question": "?", "options": "a\nb", "correct": "3"}, "right answer."),
        ({"buttons": [("Open", "not a link")]}, "Enter a valid URL."),
    ],
)
def test_what_telegram_would_refuse_is_refused_here(admin, fields, words):
    assert words in add(admin, **fields)
    assert not Post.objects.exists()


def test_rules_about_photos(admin):
    one, two = image("One"), image("Two")
    assert "Choose “Photos”" in add(admin, photos=[one])
    long = f"<p>{'a' * 1025}</p>"
    assert "Telegram allows 1,024" in add(admin, kind="photos", photos=[one], body=long)
    both = {"kind": "photos", "photos": [one, two]}
    assert "no buttons under several photos" in add(admin, buttons=[("A", "https://a.in/")], **both)
    assert not Post.objects.exists()
    add(admin, body="", **both)
    assert Post.objects.get().photos.count() == 2


def test_a_draft_can_change_completely(admin):
    chat = make_chat()
    post = make_post()
    admin.post(f"{LIST}edit/{post.pk}/", form(chat.pk, body="<p>Other</p>", pin="on"))
    post.refresh_from_db()
    assert post.targets == [str(chat.pk)] and "Other" in post.body and post.pin


# ── The post's page ──────────────────────────────────────────────────────────────────────────


@pytest.fixture
def act(admin, django_capture_on_commit_callbacks):
    def run(post: Post, action: str, **more) -> str:
        url = f"/cms-admin/telegram/posts/{post.pk}/"
        with django_capture_on_commit_callbacks(execute=True):
            assert admin.post(url, {"action": action, **more}).status_code == 302
        post.refresh_from_db()
        return admin.get(url).content.decode()

    return run


def test_send_from_the_page(act):
    post = make_post(make_chat(title="Class 9"))
    html = act(post, "send")
    assert post.status == "sent" and len(fake.calls(GROUP)) == 1
    assert 'data-state="sent"' in html and 'http-equiv="refresh"' not in html
    assert "already sent" in act(post, "send")


def test_the_page_reloads_itself_while_it_is_sending(admin):
    post = make_post(make_chat(), status="sending")
    html = admin.get(f"/cms-admin/telegram/posts/{post.pk}/").content.decode()
    assert 'http-equiv="refresh"' in html
    page = admin.get(f"{LIST}edit/{post.pk}/")
    assert page.status_code == 302 and page.url.endswith(f"/telegram/posts/{post.pk}/")


def test_send_to_me_only(act):
    post = make_post(make_chat())
    assert "Connect your own Telegram" in act(post, "to_me")
    user = get_user_model().objects.get(email=ADMIN)
    TelegramAccount.objects.create(user=user, tg_user_id=STAFF_CHAT)
    act(post, "to_me")
    assert fake.methods(STAFF_CHAT) == ["sendMessage"] and fake.calls(GROUP) == []


def test_the_schedule_is_indian_time(act):
    post = make_post(make_chat())
    assert "Choose the day and time" in act(post, "schedule", when="")
    assert "has passed" in act(post, "schedule", when="2020-01-01T10:00")
    html = act(post, "schedule", when="2090-01-01T10:00")
    assert post.status == "scheduled" and str(post.send_at).startswith("2090-01-01 04:30")
    assert "1 Jan 2090, 10:00" in html
    act(post, "unschedule")
    assert post.status == "draft"


def test_failures_are_tried_again_or_put_away(act):
    post = make_post(make_chat(), make_chat(GROUP - 1))
    fake.fail_next(GROUP, 400, reason="Bad Request: chat not found")
    html = act(post, "send")
    assert post.status == "partly_failed" and "Add it again in Telegram" in html
    act(post, "seen")
    assert post.failures_seen_at is not None
    act(post, "retry")
    assert post.status == "sent"


def test_after_it_was_sent_only_text_and_buttons_change(
    admin, act, django_capture_on_commit_callbacks
):
    chat = make_chat()
    post = make_post(chat, pin=True)
    act(post, "send")
    edit = f"{LIST}edit/{post.pk}/"
    html = admin.get(edit).content.decode()
    assert 'name="targets"' not in html and 'name="kind"' not in html
    data = {"body": rich_text("<p>Corrected</p>"), "buttons": inline_formset([])}
    with django_capture_on_commit_callbacks(execute=True):
        page = admin.post(edit, nested_form_data(data), follow=True).content.decode()
    assert "Corrected" in page
    assert fake.calls(GROUP)[-1]["params"]["text"] == "Corrected"
    post.refresh_from_db()
    assert (post.status, post.targets) == ("sent", [str(chat.pk)])


def test_a_post_that_went_out_meanwhile_is_not_overwritten(admin, monkeypatch):
    post = make_post(make_chat())
    real = post_admin.PostForm.clean

    def slow(self):  # the minute beat sends it while the form is being checked
        Post.objects.filter(pk=post.pk).update(status="sent")
        return real(self)

    monkeypatch.setattr(post_admin.PostForm, "clean", slow)
    html = admin.post(f"{LIST}edit/{post.pk}/", form(body="<p>Late</p>"), follow=True)
    assert "went out while you were writing" in html.content.decode()
    post.refresh_from_db()
    assert post.status == "sent" and "Late" not in post.body


def test_a_post_in_the_list_opens_its_page(admin):
    chat = make_chat()
    draft, sent = make_post(chat, body="<p>Holiday</p>"), make_post(chat, status="sent")
    html = admin.get(LIST).content.decode()
    for post in (draft, sent):
        assert f'<a href="/cms-admin/telegram/posts/{post.pk}/">' in html
    assert (
        f'class="button button-small" href="/cms-admin/telegram/posts/{draft.pk}/">Send or' in html
    )
    assert "data-bulk-action" not in html  # "Delete" beside ticked posts can't reach the chats
    page = admin.get(f"/cms-admin/telegram/posts/{draft.pk}/").content.decode()
    assert "Send to me only" in page and '<summary class="button">Send it now to' in page
    page = admin.get(f"/cms-admin/telegram/posts/{sent.pk}/").content.decode()
    assert '<summary class="button button-secondary">Delete it everywhere' in page
    assert "Delete this draft" not in page and f'href="{LIST}"' in page


def test_a_draft_without_a_chat_offers_no_send_button(admin):
    post = make_post()
    html = admin.get(f"/cms-admin/telegram/posts/{post.pk}/").content.decode()
    assert "No chat chosen yet" in html and "Send it now to" not in html
    assert f'href="{LIST}delete/{post.pk}/">Delete this draft' in html


def test_the_page_looks_again_after_deleting_until_it_is_done(
    admin, django_capture_on_commit_callbacks
):
    post = make_post(make_chat(), status="sent")
    url = f"/cms-admin/telegram/posts/{post.pk}/"
    assert f'content="2;url={url}?wait=4"' in admin.get(f"{url}?wait=5").content.decode()
    assert f'content="2;url={url}?wait=4"' in admin.get(f"{url}?wait=999").content.decode()
    for typed in ("0", "-1", "x"):
        assert 'http-equiv="refresh"' not in admin.get(url, {"wait": typed}).content.decode()
    with django_capture_on_commit_callbacks(execute=True):
        assert admin.post(url, {"action": "delete"}).url == f"{url}?wait=5"
    Post.objects.filter(pk=post.pk).update(status="deleted")
    html = admin.get(f"{url}?wait=5").content.decode()
    assert 'http-equiv="refresh"' not in html and "Remove it from the list" in html


def test_the_list_and_its_filters(admin):
    make_post(body="<p>Holiday on Monday</p>")
    make_post(body="<p>Later news</p>", status="scheduled", send_at=timezone.now())
    make_post(body="<p>Broken news</p>", status="failed")
    seen = make_post(body="<p>Old trouble</p>", status="partly_failed")
    Post.objects.filter(pk=seen.pk).update(failures_seen_at=timezone.now() - timedelta(days=1))

    def shown(**query) -> str:
        return admin.get(LIST, query).content.decode()

    assert all(words in shown() for words in ("Holiday", "Later news", "Broken", "Old trouble"))
    assert "Holiday" in shown(status="draft") and "Later news" not in shown(status="draft")
    assert "Broken" in shown(status="failed") and "Old trouble" not in shown(status="failed")
    assert "Holiday" in shown(q="Monday") and "Broken" not in shown(q="Monday")


def test_a_post_in_a_chat_is_not_deleted_from_the_list(admin):
    out, draft = make_post(make_chat(), status="sent"), make_post()
    kept = admin.post(f"{LIST}delete/{out.pk}/", follow=True).content.decode()
    assert "Delete it from the chats first" in kept
    admin.post(f"{LIST}delete/{draft.pk}/")
    assert list(Post.objects.all()) == [out]
