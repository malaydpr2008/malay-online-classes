"""023 US1: what is new on the website makes one post, in each chat's language (FR-003 to 009)."""

from datetime import timedelta

import pytest
from django.utils import timezone
from wagtail.models import Page

from blog.tests.factories import article, blog_site, translate
from courses.models import ChapterPage, LessonPage
from courses.tests.factories import course, site, translate_course
from qa.tests.factories import answers_site, question, translate_question
from telegram import auto, fake, markup, posts, tasks
from telegram.models import AutoRule, Noticed, Post, Source

from .groups import GROUP, connected, make_chat

pytestmark = pytest.mark.django_db
CHANNEL = -1_002_000


@pytest.fixture(autouse=True)
def _rules(settings):
    """The rules began a month ago; the website is at a known address."""
    settings.SITE_URL = "https://example.in"
    auto.rules()
    AutoRule.objects.update(since=timezone.now() - timedelta(days=30))


@pytest.fixture
def send(django_capture_on_commit_callbacks):
    def run(post: Post, how=posts.send) -> Post:
        with django_capture_on_commit_callbacks(execute=True):
            how(post)
        return Post.objects.get(pk=post.pk)

    return run


def plain(html: str) -> str:
    return markup.convert(html).plain


def button(post: Post) -> tuple[str, ...]:
    found = post.buttons.get()
    return found.label, found.url, found.label_hi, found.url_hi


def test_a_new_article_makes_one_draft():
    chat, _ = make_chat(), blog_site()
    page = article("How to <study>", "how-to-study", dek="A short & good guide")
    auto.notice()
    post = Post.objects.get()
    assert (post.status, post.source, post.follows) == ("draft", "article", True)
    assert (post.source_key, post.targets) == (page.translation_key, [str(chat.pk)])
    assert plain(post.body) == "📝 How to <study>\n\nA short & good guide" and post.body_hi == ""
    assert button(post) == ("Read the article", "https://example.in/blog/how-to-study", "", "")
    assert fake.calls(GROUP) == []  # a draft: staff send it
    for _ in range(2):
        auto.notice()
    page.save_revision().publish()  # published again
    auto.notice()
    assert Post.objects.count() == 1
    post.delete()
    auto.notice()
    assert not Post.objects.exists() and Noticed.objects.get().post is None


def test_a_course_and_an_answer():
    make_chat()
    answers_site()
    found = course("Algebra", "algebra")
    question("What is a fraction?", "fraction")
    auto.notice()
    by = {post.source: post for post in Post.objects.all()}
    assert set(by) == {"course", "question"}  # its first lessons are covered by the course's post
    assert plain(by["course"].body) == "🎓 New course: Algebra\n\nAlgebra for everyone"
    assert button(by["course"])[:2] == ("Open the course", "https://example.in/courses/algebra")
    answer = "❓ What is a fraction?\n\nA new video answer is on our website."
    assert plain(by["question"].body) == answer
    assert button(by["question"])[1] == "https://example.in/answers/fraction"
    assert Noticed.objects.filter(kind="lessons", post=None).count() == found.lesson_count


def test_a_course_without_a_lesson_waits_until_it_is_public():
    make_chat()
    site()
    found = course(chapters=1, lessons=0, resource_lesson=False)
    auto.notice()
    assert not Post.objects.exists()
    chapter = ChapterPage.objects.child_of(found).get()
    chapter.add_child(instance=LessonPage(title="First", slug="first", live=False))
    LessonPage.objects.get().save_revision().publish()
    auto.notice()
    assert Post.objects.get().source == "course"


def test_what_is_older_than_the_rule_is_not_new():
    make_chat()
    blog_site()
    page = article()
    AutoRule.objects.update(since=timezone.now())
    translate(page)  # an English or Hindi version that comes later isn't a new page
    auto.notice()
    assert not Post.objects.exists() and not Noticed.objects.exists()


def test_not_more_than_a_week_back():
    make_chat()
    blog_site()
    page = article()
    Page.objects.filter(pk=page.pk).update(first_published_at=timezone.now() - timedelta(days=8))
    auto.notice()
    assert not Post.objects.exists()


def test_off_means_nothing_and_no_bot_means_nothing(settings):
    make_chat()
    blog_site()
    AutoRule.objects.filter(kind=Source.ARTICLE).update(mode="off")
    article()
    auto.notice()
    AutoRule.objects.update(mode="draft")
    settings.TELEGRAM_BOT_TOKEN = ""
    auto.notice()
    assert not Post.objects.exists()


def test_without_a_chat_nothing_is_made_or_caught_up():
    blog_site()
    article()
    auto.notice()
    make_chat()
    auto.notice()
    assert not Post.objects.exists() and Noticed.objects.count() == 1


def test_the_draft_follows_its_page_until_staff_change_it():
    make_chat()
    blog_site()
    page = article()
    auto.notice()
    page.title = "Better title"
    page.save_revision().publish()
    translate(page)
    auto.notice()
    post = Post.objects.get()
    assert "Better title" in post.body and "गणित कैसे पढ़ें" in post.body_hi
    hindi = ("लेख पढ़ें", f"https://example.in/hi/blog/{page.slug}")
    assert button(post)[2:] == hindi
    posts.stop_following(post)
    page.title = "Third title"
    page.save_revision().publish()
    auto.notice()
    assert "Better title" in Post.objects.get().body


def test_each_chat_gets_its_language(send):
    make_chat()
    make_chat(CHANNEL, kind="channel", language="hi")
    answers_site()
    page = question()
    translate_question(page)
    auto.notice()
    post = send(Post.objects.get())
    assert post.status == "sent"
    sent = {chat: fake.calls(chat)[0] for chat in (GROUP, CHANNEL)}
    assert {call["method"] for call in sent.values()} == {"sendPhoto"}
    assert all(call["files"] for call in sent.values())  # its own card for each
    english, hindi = sent[GROUP]["params"], sent[CHANNEL]["params"]
    assert page.title in english["caption"] and "भिन्न असल में क्या है?" in hindi["caption"]
    urls = [p["reply_markup"]["inline_keyboard"][0][0]["url"] for p in (english, hindi)]
    path = f"/answers/{page.slug}"
    assert urls == [f"https://example.in{path}", f"https://example.in/hi{path}"]
    send(post, lambda post: posts.change(post, "edit"))
    edits = [fake.calls(chat)[-1] for chat in (GROUP, CHANNEL)]
    assert [edit["method"] for edit in edits] == ["editMessageCaption"] * 2
    assert page.title in edits[0]["params"]["caption"]
    assert "भिन्न असल में क्या है?" in edits[1]["params"]["caption"]


def test_a_page_in_one_language_goes_to_every_chat_in_it(send):
    make_chat()
    make_chat(CHANNEL, language="hi")
    blog_site()
    article("केवल हिंदी", "only-hindi", language="hi")
    auto.notice()
    post = Post.objects.get()
    assert "केवल हिंदी" in post.body and post.body_hi == ""
    assert button(post)[:2] == ("लेख पढ़ें", "https://example.in/hi/blog/only-hindi")
    card = auto.card(post, "en")
    assert card is not None and card.locale == "hi"
    send(post)
    assert fake.calls(GROUP)[0]["params"]["caption"] == fake.calls(CHANNEL)[0]["params"]["caption"]


def test_the_card_is_in_the_language_of_the_text():
    make_chat()
    site()
    found = course()
    translate_course(found)
    auto.notice()
    post = Post.objects.get(source="course")
    cards = [auto.card(post, language) for language in ("en", "hi")]
    assert [card.locale for card in cards if card] == ["en", "hi"]
    post.body_hi = ""  # staff took the Hindi text out
    card = auto.card(post, "hi")
    assert card is not None and card.locale == "en"
    assert auto.picture(card)[:2] == b"\xff\xd8"  # a JPEG


def test_a_page_that_is_gone_is_not_sent(send):
    make_chat()
    blog_site()
    page = article()
    auto.notice()
    page.unpublish()
    auto.notice()
    post = Post.objects.get()
    with pytest.raises(posts.NotNow, match="isn't on the website any more"):
        posts.send(post)
    Post.objects.update(status="scheduled", send_at=timezone.now())
    send(post, lambda post: posts.start_due())
    post.refresh_from_db()
    assert post.status == "failed" and fake.calls(GROUP) == []
    assert "isn't on the website any more" in post.deliveries.get().error


def test_by_itself_ten_minutes_later(django_capture_on_commit_callbacks):
    make_chat()
    blog_site()
    AutoRule.objects.update(mode="send")
    article()
    tasks.notice_new.run()
    post = Post.objects.get()
    assert post.status == "scheduled" and post.send_at is not None
    assert timedelta(minutes=9) < post.send_at - timezone.now() <= timedelta(minutes=10)
    Post.objects.update(send_at=timezone.now())
    with django_capture_on_commit_callbacks(execute=True):
        tasks.due.run()
    assert Post.objects.get().status == "sent" and fake.methods(GROUP) == ["sendPhoto"]


def test_only_the_chosen_chats():
    chosen = make_chat()
    make_chat(CHANNEL)
    blog_site()
    AutoRule.objects.update(targets=[str(chosen.pk), "999"])
    article()
    auto.notice()
    assert Post.objects.get().targets == [str(chosen.pk)]


def test_one_kind_that_fails_does_not_stop_the_others(monkeypatch):
    make_chat()
    blog_site()
    article()

    def broken():
        raise RuntimeError("no courses")

    monkeypatch.setitem(auto.PUBLIC, Source.COURSE, broken)
    auto.notice()
    assert Post.objects.get().source == "article"


def test_the_author_sees_both_languages(send):
    make_chat()
    blog_site()
    translate(article())
    user = connected("staff@example.com", 77)
    auto.notice()
    send(Post.objects.get(), lambda post: posts.show_me(post, user))
    assert fake.methods(77) == ["sendPhoto", "sendPhoto"]
