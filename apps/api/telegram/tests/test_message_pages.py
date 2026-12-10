"""022 US2: writing a message to members, its page and the list (FR-014 to FR-018)."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from wagtail.test.utils.form_data import inline_formset, nested_form_data, rich_text

from telegram import fake, member_delivery
from telegram.models import Membership, Post, TelegramAccount

from .groups import ADMIN, admin_client, connected, make_chat, make_post, make_text

pytestmark = pytest.mark.django_db
LIST = "/cms-admin/telegram/messages/"
ADD = "/cms-admin/snippets/telegram/post/add/?to=members"
EDIT = "/cms-admin/snippets/telegram/post/edit"


@pytest.fixture
def admin():
    return admin_client()


def form(body="<p>Hello</p>", body_hi="", buttons=(), **more):
    data = nested_form_data(
        {
            "kind": "text",
            "body": rich_text(body),
            "body_hi": rich_text(body_hi),
            "document": "",
            "photos": inline_formset([]),
            "buttons": inline_formset([{"label": a, "url": b} for a, b in buttons]),
        }
    )
    return {**data, **more}


def page(client, post: Post) -> str:
    response = client.get(f"/cms-admin/telegram/posts/{post.pk}/")
    assert response.status_code == 200
    return response.content.decode()


@pytest.fixture
def act(admin, django_capture_on_commit_callbacks):
    def run(post: Post, action: str, **more) -> str:
        url = f"/cms-admin/telegram/posts/{post.pk}/"
        with django_capture_on_commit_callbacks(execute=True):
            assert admin.post(url, {"action": action, **more}).status_code == 302
        post.refresh_from_db()
        return page(admin, post)

    return run


def test_the_form_is_for_people_not_for_chats(admin):
    chat = make_chat(title="Class 9 group")
    html = admin.get(ADD).content.decode()
    assert 'name="a_class"' in html and f'name="in_chat" value="{chat.pk}"' in html
    assert 'name="body_hi"' in html and "Save and go to sending" in html
    assert 'name="targets"' not in html and 'value="poll"' not in html
    assert 'action="/cms-admin/snippets/telegram/post/add/?to=members"' in html
    assert f'href="{LIST}"' in html  # the crumbs lead to its own list


def test_saving_keeps_a_draft_and_counts_who_gets_it(admin):
    chat, people = make_chat(), [connected(f"p{n}@example.com", 10 + n) for n in range(3)]
    for user in people:
        Membership.objects.create(chat=chat, user=user)
    TelegramAccount.objects.filter(user=people[0]).update(updates_off_at=timezone.now())
    connected("elsewhere@example.com", 99)
    data = form(body_hi="<p>नमस्ते</p>", in_chat=[str(chat.pk), "x"], verified="")
    html = admin.post(ADD, data, follow=True).content.decode()
    post = Post.objects.get()
    assert (post.to, post.status, post.author.email) == ("members", "draft", ADMIN)
    assert post.audience == {"answers": {}, "verified": False, "chats": [chat.pk]}
    assert "2 people will get it." in html and "1 more match but won&#x27;t" in html
    assert "1 turned messages off" in html and "नमस्ते" in html
    assert "Send it now to 2 people" in html and f"in {chat.title}" in html
    assert fake.calls(11) == []


def test_the_ticks_stay_when_something_is_wrong(admin):
    data = form(body="", a_class=["class-9", "made-up"], verified="1")
    html = admin.post(ADD, data).content.decode()
    assert "Write the text." in html and not Post.objects.exists()
    assert 'value="class-9" checked' in html and 'name="verified" value="1" checked' in html


def test_a_hindi_text_has_the_same_limit(admin):
    html = admin.post(ADD, form(body_hi=f"<p>{'क' * 4097}</p>")).content.decode()
    assert "shorten it by 1." in html


def test_nobody_matches_so_there_is_no_send_button(admin):
    html = page(admin, make_post(to="members"))
    assert "there is no send button" in html and "Send it now" not in html


def test_send_from_the_page(admin, act):
    connected("p@example.com", 10)
    post = make_post(to="members")
    html = act(post, "send")
    assert post.status == "sent" and "1 person got it." in html
    assert 'data-state="sent">1' in html and "Delete it everywhere" in html
    assert "Try the failed" not in html and "Pin everywhere" not in html
    assert "48 hours ago" not in html
    Post.objects.update(sent_at=timezone.now() - timedelta(hours=50))
    html = page(admin, post)
    assert "Delete it everywhere" not in html and "48 hours ago" in html
    assert "Remove it from the list" in html
    admin.post(f"/cms-admin/snippets/telegram/post/delete/{post.pk}/")
    assert not Post.objects.exists()


def test_progress_and_stop(admin, act, monkeypatch):
    users = [connected(f"p{n}@example.com", 10 + n) for n in range(3)]
    post = make_post(to="members", status="sending")
    for user, status in zip(users, ("sent", "waiting", "waiting"), strict=True):
        post.member_deliveries.create(user=user, status=status)
    html = page(admin, post)
    assert "1 of 3 done." in html and 'http-equiv="refresh"' in html and "Stop sending" in html
    html = act(post, "stop")
    assert post.status == "stopped" and "1 person got it." in html
    assert "Not sent: you stopped it" in html and 'http-equiv="refresh"' not in html
    assert "any more" in act(post, "stop")
    assert member_delivery.run(post.pk) is None


def test_the_fourth_in_a_week_warns(admin):
    connected("p@example.com", 10)
    post = make_post(to="members")
    for _ in range(2):
        make_post(to="members", status="sent", sent_at=timezone.now())
    assert 'data-testid="message-many"' not in page(admin, post)
    make_post(to="members", status="sent", sent_at=timezone.now())
    html = page(admin, post)
    assert 'data-testid="message-many"' in html and "Send it now to 1 person" in html


def test_correcting_after_it_was_sent(admin, act, django_capture_on_commit_callbacks):
    connected("p@example.com", 10, preferred_language="hi")
    post = make_post(to="members")
    act(post, "send")
    html = admin.get(f"{EDIT}/{post.pk}/").content.decode()
    assert 'name="body_hi"' in html
    assert 'name="a_class"' not in html and 'name="kind"' not in html
    data = {
        "body": rich_text("<p>Right</p>"),
        "body_hi": rich_text("<p>सही</p>"),
        "buttons": inline_formset([]),
    }
    with django_capture_on_commit_callbacks(execute=True):
        admin.post(f"{EDIT}/{post.pk}/", nested_form_data(data))
    assert fake.texts(10)[-1] == "सही"


def test_failures_by_reason(admin, act):
    for number in range(2):
        connected(f"p{number}@example.com", 10 + number)
        fake.fail_next(10 + number, 400, reason="Bad Request: chat not found")
    post = make_post(to="members")
    html = act(post, "send")
    assert f"2: {member_delivery.GONE}".replace("'", "&#x27;") in html
    act(post, "seen")
    assert post.failures_seen_at is not None
    assert "2 people got it." in act(post, "retry")


def test_the_list_has_messages_only(admin):
    chat = make_chat()
    make_post(chat, body="<p>For a chat</p>")
    make_post(to="members", body="<p>For people</p>", audience={"chats": [chat.pk]})
    make_post(to="members", body="<p>Gone out</p>", status="sent", counts={"sent": 7})
    html = admin.get(LIST).content.decode()
    assert "For people" in html and "For a chat" not in html and f"in {chat.title}" in html
    assert "<td>7</td>" in html
    posts = admin.get("/cms-admin/snippets/telegram/post/").content.decode()
    assert "For a chat" in posts and "For people" not in posts


def test_the_list_has_pages(admin, django_assert_max_num_queries):
    for number in range(27):
        make_post(to="members", body=f"<p>Message {number:02d}</p>")
    admin.get(LIST)
    with django_assert_max_num_queries(40):
        html = admin.get(LIST).content.decode()
    assert "Page 1 of 2" in html and "Message 26" in html and "Message 00" not in html
    assert "Message 00" in admin.get(LIST, {"p": 2}).content.decode()


def test_what_failed_is_found_from_the_dashboard(admin):
    make_post(to="members", body="<p>Broken one</p>", status="partly_failed")
    html = admin.get("/cms-admin/snippets/telegram/post/?status=failed").content.decode()
    assert "Broken one" in html


# ── US3: saved texts ─────────────────────────────────────────────────────────────────────────


def body_in(client, url: str) -> str:
    return client.get(url).context["form"].instance.body


def test_a_post_or_a_message_starts_from_a_saved_text(admin):
    posts = "/cms-admin/snippets/telegram/post/add/"
    assert 'data-testid="saved-texts"' not in admin.get(posts).content.decode()
    text = make_text()
    html = admin.get(posts).content.decode()
    for name in ("Holiday", "Holiday, Hindi", "Holiday, both"):
        assert f">{name}</a>" in html
    assert body_in(admin, f"{posts}?text={text.pk}") == text.body
    assert body_in(admin, f"{posts}?text={text.pk}&words=hi") == text.body_hi
    assert body_in(admin, f"{posts}?text={text.pk}&words=both") == text.body + text.body_hi
    assert body_in(admin, f"{posts}?text=999") == body_in(admin, f"{posts}?text=x") == ""
    message = admin.get(f"{ADD}&text={text.pk}")
    instance = message.context["form"].instance
    assert (instance.body, instance.body_hi) == (text.body, text.body_hi)
    assert ">Holiday, Hindi</a>" not in message.content.decode()


def test_what_is_written_is_a_copy(admin):
    text = make_text()
    admin.post(f"{ADD}&text={text.pk}", form(body="<p>Changed</p>"))
    assert "Changed" in Post.objects.get().body
    text.refresh_from_db()
    assert text.body == "<p>No class tomorrow</p>"


def test_a_post_is_kept_as_a_saved_text(admin, act):
    from telegram.models import SavedText

    post = make_post(make_chat())
    assert "name first" in act(post, "save_text", name=" ")
    assert "Saved as “Opening”" in act(post, "save_text", name="Opening")
    assert SavedText.objects.get().body == post.body
    assert "already a saved text" in act(post, "save_text", name="Opening")


def test_the_saved_texts_form(admin):
    url = "/cms-admin/snippets/telegram/savedtext/"
    data = {"name": "Holiday", "body": rich_text("<p>No class</p>"), "body_hi": rich_text("")}
    html = admin.post(f"{url}add/", data, follow=True).content.decode()
    assert "Write a post with it" in html and "Message members with it" in html
    assert "already exists" in admin.post(f"{url}add/", data).content.decode()
    long = {**data, "name": "Long", "body": rich_text(f"<p>{'a' * 4097}</p>")}
    assert "shorten it by 1." in admin.post(f"{url}add/", long).content.decode()


def test_the_authors_own_look(act):
    post = make_post(to="members")
    assert "Connect your own Telegram" in act(post, "to_me")
    user = get_user_model().objects.get(email=ADMIN)
    TelegramAccount.objects.create(user=user, tg_user_id=800)
    act(post, "to_me")
    assert fake.methods(800) == ["sendMessage"] and post.status == "draft"
