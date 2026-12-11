"""023 US3: Telegram → Automatic posts, the bot's drafts in the list, the form and the dashboard."""

from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone
from wagtail.test.utils.form_data import rich_text

from blog.tests.factories import article, blog_site, translate
from telegram import auto, fake
from telegram.models import AutoRule, Chat, Post

from .groups import GROUP, admin_client, make_chat, make_post, make_topic

pytestmark = pytest.mark.django_db
PAGE = "/cms-admin/telegram/automatic/"
LIST = "/cms-admin/snippets/telegram/post/"
WAITING = "Automatic Telegram posts to check"


@pytest.fixture
def admin():
    return admin_client()


@pytest.fixture
def draft():
    """The bot's draft about an article in both languages, for a chat in each."""
    make_chat(title="Class 9")
    make_chat(-1_002_000, title="Hindi channel", language="hi")
    blog_site()
    auto.rules()
    AutoRule.objects.update(since=timezone.now() - timedelta(days=1))
    translate(article())
    auto.notice()
    return Post.objects.get()


def rules(**changed):
    """The form as the page sends it: drafts, for the first chat."""
    chat = Chat.objects.order_by("pk")[0]
    data: dict[str, Any] = {"action": "rules"}
    for kind in ("course", "article", "question", "lessons"):
        data |= {f"mode_{kind}": "draft", f"targets_{kind}": [str(chat.pk)]}
    return {**data, **changed}


def test_at_first_everything_is_a_draft_for_every_chat(admin):
    chat = make_chat(is_forum=True)
    topic = make_topic(chat)
    html = admin.get(PAGE).content.decode()
    for name in ("New courses", "New articles", "New Answers", "New lessons"):
        assert name in html
    assert html.count('value="draft" checked') == 4
    assert html.count(f'value="{chat.pk}" checked') == 4
    assert f'value="{chat.pk}:{topic.pk}" checked' not in html
    assert "Send it by itself, at 7 pm" in html and "10 minutes after" in html


def test_without_a_chat_it_says_where_to_begin(admin):
    html = admin.get(PAGE).content.decode()
    assert "The bot is in no chat yet" in html and "/cms-admin/telegram/chats/" in html


def test_saving_the_rules(admin):
    first = make_chat()
    auto.rules()
    AutoRule.objects.update(since=timezone.now() - timedelta(days=30))
    AutoRule.objects.filter(kind="question").update(mode="off")
    admin.post(PAGE, rules(mode_article="send", mode_lessons="off", targets_course=[]))
    by = {rule.kind: rule for rule in AutoRule.objects.all()}
    assert {kind: rule.mode for kind, rule in by.items()} == {
        "course": "draft",
        "article": "send",
        "question": "draft",
        "lessons": "off",
    }
    assert by["course"].targets == []
    assert by["article"].targets is None  # every chat ticked: one added later is in it too
    new = timezone.now() - timedelta(minutes=1)
    assert by["question"].since > new > by["article"].since  # turned on: nothing older is news
    make_chat(-1_002_000)
    admin.post(PAGE, rules())
    assert AutoRule.objects.get(kind="article").targets == [str(first.pk)]


def test_by_itself_needs_a_chat(admin):
    make_chat()
    response = admin.post(PAGE, rules(mode_article="send", targets_article=[]), follow=True)
    assert "New articles: tick at least one chat. Nothing saved." in response.content.decode()
    assert not AutoRule.objects.exclude(mode="draft").exists()
    assert admin.post(PAGE, rules(mode_article="nonsense")).status_code == 404
    assert admin.post(PAGE, {"action": "nonsense"}).status_code == 404


def test_the_language_of_each_chat(admin):
    chat, other = make_chat(), make_chat(-1_002_000)
    data = {"action": "languages", f"language_{chat.pk}": "hi", f"language_{other.pk}": "fr"}
    html = admin.post(PAGE, data, follow=True).content.decode()
    assert '<option value="hi" selected>' in html
    chat.refresh_from_db()
    other.refresh_from_db()
    assert (chat.language, other.language) == ("hi", "en")


def test_the_dashboard_leads_to_the_drafts(admin, draft):
    make_post(body="<p>Written by staff</p>")
    assert WAITING in admin.get("/cms-admin/").content.decode()
    html = admin.get(f"{LIST}?status=auto").content.decode()
    assert "Automatic: New articles" in html and "Written by staff" not in html
    assert "Send or schedule" in html
    assert "Check the waiting drafts (1)" in admin.get(PAGE).content.decode()
    draft.delete()
    assert WAITING not in admin.get("/cms-admin/").content.decode()


def test_its_page_shows_both_languages(admin, draft, django_capture_on_commit_callbacks):
    url = f"/cms-admin/telegram/posts/{draft.pk}/"
    html = admin.get(url).content.decode()
    assert "a new article is on the website" in html and "Open the page" in html
    assert "In the chats in Hindi" in html and "लेख पढ़ें" in html
    assert html.count('src="/og/article/') == 2
    assert "Class 9</li>" in html and "Hindi channel (Hindi)" in html
    assert "Send it now to 2 chats" in html
    with django_capture_on_commit_callbacks(execute=True):
        admin.post(url, {"action": "send"})
    draft.refresh_from_db()
    assert draft.status == "sent" and len(fake.calls(GROUP)) == 1


def test_a_page_that_is_gone_is_said_so(admin, draft):
    from blog.models import ArticlePage

    for page in ArticlePage.objects.all():
        page.unpublish()
    html = admin.get(f"/cms-admin/telegram/posts/{draft.pk}/").content.decode()
    assert "isn't on the website any more" in html


def form(draft: Post, **changed):
    chats = list(draft.targets)
    data = {"targets": chats, "body": draft.body, "body_hi": draft.body_hi, **changed}
    return {**data, "body": rich_text(data["body"]), "body_hi": rich_text(data["body_hi"])}


def test_changing_the_bots_words_ends_following(admin, draft):
    edit = f"{LIST}edit/{draft.pk}/"
    html = admin.get(edit).content.decode()
    assert 'name="body_hi"' in html and 'name="targets"' in html
    assert 'name="kind"' not in html and "buttons-TOTAL_FORMS" not in html
    admin.post(edit, form(draft, targets=draft.targets[:1]))
    draft.refresh_from_db()
    assert draft.follows and len(draft.targets) == 1  # other chats, the same words
    response = admin.post(edit, form(draft, body="<p>My own words</p>"))
    assert response.status_code == 302
    draft.refresh_from_db()
    assert not draft.follows and "My own words" in draft.body
    assert draft.buttons.count() == 1


def test_the_hindi_text_has_the_captions_limit(admin, draft):
    edit = f"{LIST}edit/{draft.pk}/"
    html = admin.post(edit, form(draft, body_hi=f"<p>{'क' * 1025}</p>")).content.decode()
    assert "shorten it by 1." in html


def test_a_sent_one_can_be_corrected(admin, draft, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        admin.post(f"/cms-admin/telegram/posts/{draft.pk}/", {"action": "send"})
    draft.refresh_from_db()
    edit = f"{LIST}edit/{draft.pk}/"
    assert 'name="body_hi"' in admin.get(edit).content.decode()
    with django_capture_on_commit_callbacks(execute=True):
        admin.post(edit, form(draft, body_hi="<p>ठीक किया</p>"))
    assert "ठीक किया" in fake.calls(-1_002_000)[-1]["params"]["caption"]
    assert fake.methods(-1_002_000)[-1] == "editMessageCaption"
