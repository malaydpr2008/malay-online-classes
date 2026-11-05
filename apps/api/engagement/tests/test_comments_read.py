"""Anyone reads a discussion; only allow-listed fields reach them (FR-006, FR-010, FR-011)."""

import json
from datetime import timedelta

import pytest
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from courses.models import CoursePage
from courses.tests.factories import course, site
from engagement.models import Comment

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


@pytest.fixture
def ref(page):
    return {"content_type": ContentType.objects.get_for_model(CoursePage), "object_id": page.pk}


def url(page):
    return f"/api/v1/engagement/course/{page.translation_key}/comments/"


def add(author, ref, text="Hello", age=0, **extra):
    comment = Comment.objects.create(author=author, text=text, **ref, **extra)
    if age:
        Comment.objects.filter(pk=comment.pk).update(
            created_at=timezone.now() - timedelta(minutes=age)
        )
    return comment


def test_visitors_read_comments_and_replies(anon, page, ref, learner, other):
    top = add(learner, ref, "First")
    add(other, ref, "A reply", parent=top)
    response = anon.get(url(page))
    assert response.status_code == 200
    item = response.json()["results"][0]
    assert item["text"] == "First"
    assert item["author"]["name"] == "Priya S."
    assert item["reply_count"] == 1
    assert item["replies"][0]["text"] == "A reply"
    assert item["viewer"]["can_report"] is False


def test_no_private_field_reaches_a_response(anon, page, ref, learner):
    add(learner, ref, "First", flagged_words=["secretword"])
    text = json.dumps(anon.get(url(page)).json())
    for private in ("Priya Sharma", "learner@example.com", "secretword", "avatar", "phone"):
        assert private not in text
    item = anon.get(url(page)).json()["results"][0]
    assert set(item) == {
        "id",
        "parent",
        "status",
        "text",
        "author",
        "created_at",
        "edited",
        "is_pinned",
        "is_instructor_answer",
        "reply_count",
        "replies",
        "viewer",
    }
    assert set(item["author"]) == {"name", "is_instructor"}


def test_blank_name_has_no_name_for_the_ui_to_translate(anon, page, ref, other):
    other.full_name = ""
    other.save()
    add(other, ref)
    assert anon.get(url(page)).json()["results"][0]["author"]["name"] is None


def test_newest_first_with_earliest_replies_first(anon, page, ref, learner):
    old = add(learner, ref, "Old", age=10)
    add(learner, ref, "New", age=1)
    add(learner, ref, "Second reply", parent=old, age=2)
    add(learner, ref, "First reply", parent=old, age=3)
    results = anon.get(url(page)).json()["results"]
    assert [item["text"] for item in results] == ["New", "Old"]
    assert [reply["text"] for reply in results[1]["replies"]] == ["First reply", "Second reply"]


def test_three_replies_shown_and_the_rest_on_request(anon, page, ref, learner):
    top = add(learner, ref, "Top", age=100)
    for n in range(25):
        add(learner, ref, f"Reply {n}", parent=top, age=50 - n)
    item = anon.get(url(page)).json()["results"][0]
    assert item["reply_count"] == 25
    assert [reply["text"] for reply in item["replies"]] == ["Reply 0", "Reply 1", "Reply 2"]
    first = anon.get(f"/api/v1/comments/{top.pk}/replies/").json()
    assert len(first["results"]) == 20 and first["next"]
    rest = anon.get(f"/api/v1/comments/{top.pk}/replies/?cursor={first['next']}").json()
    assert [reply["text"] for reply in rest["results"]] == [f"Reply {n}" for n in range(20, 25)]
    assert rest["next"] is None


def test_paging_is_stable_when_new_comments_arrive(anon, page, ref, learner):
    for n in range(25):
        add(learner, ref, f"C{n}", age=100 - n)
    first = anon.get(url(page)).json()
    assert len(first["results"]) == 20
    add(learner, ref, "Brand new")
    second = anon.get(url(page), {"cursor": first["next"]}).json()
    assert [item["text"] for item in second["results"]] == ["C4", "C3", "C2", "C1", "C0"]
    assert second["next"] is None


def test_bad_cursor_starts_at_the_top(anon, page, ref, learner):
    add(learner, ref)
    assert len(anon.get(url(page), {"cursor": "%%%"}).json()["results"]) == 1


def test_pinned_comes_first_on_the_first_page_only(anon, page, ref, learner):
    add(learner, ref, "Pinned", age=500, is_pinned=True)
    for n in range(21):
        add(learner, ref, f"C{n}", age=100 - n)
    first = anon.get(url(page)).json()
    assert first["pinned"]["text"] == "Pinned"
    assert "Pinned" not in [item["text"] for item in first["results"]]
    second = anon.get(url(page), {"cursor": first["next"]}).json()
    assert second["pinned"] is None


@pytest.mark.parametrize(
    ("state", "status"),
    [
        ("deleted", "placeholder_deleted"),
        ("hidden", "placeholder_removed"),
        ("held", "placeholder_removed"),
    ],
)
def test_placeholder_keeps_a_thread_without_text_or_author(
    anon, page, ref, learner, other, state, status
):
    top = add(learner, ref, "" if state == "deleted" else "Secret", state=state)
    add(other, ref, "A reply", parent=top)
    item = anon.get(url(page)).json()["results"][0]
    assert item["status"] == status
    assert item["text"] is None and item["author"] is None
    assert item["replies"][0]["text"] == "A reply"


@pytest.mark.parametrize("state", ["deleted", "hidden", "held"])
def test_no_placeholder_without_a_public_reply(anon, page, ref, learner, state):
    add(learner, ref, "" if state == "deleted" else "Secret", state=state)
    assert anon.get(url(page)).json()["results"] == []


def test_authors_see_their_own_held_and_hidden_comments(api, anon, page, ref, learner):
    add(learner, ref, "Waiting", state="held")
    add(learner, ref, "Removed", state="hidden")
    statuses = {item["text"]: item["status"] for item in api.get(url(page)).json()["results"]}
    assert statuses == {"Waiting": "held", "Removed": "hidden"}
    assert anon.get(url(page)).json()["results"] == []


def test_inactive_authors_are_hidden_until_they_return(anon, page, ref, other):
    add(other, ref, "Mine")
    other.is_active = False
    other.save()
    assert anon.get(url(page)).json()["results"] == []
    assert (
        anon.get(f"/api/v1/engagement/course/{page.translation_key}/").json()["comment_count"] == 0
    )
    other.is_active = True
    other.save()
    assert anon.get(url(page)).json()["results"][0]["text"] == "Mine"


def test_summary_counts_public_comments_only(anon, page, ref, learner, other):
    top = add(learner, ref, "One")
    add(other, ref, "Two", parent=top)
    add(learner, ref, "Waiting", state="held")
    summary = anon.get(f"/api/v1/engagement/course/{page.translation_key}/").json()
    assert summary["comment_count"] == 2
    assert summary["comments_open"] is True


def test_closed_comments_stay_readable(anon, page, ref, learner):
    add(learner, ref, "Before")
    page.allow_comments = False
    page.save()
    assert anon.get(url(page)).json()["results"][0]["text"] == "Before"
    summary = anon.get(f"/api/v1/engagement/course/{page.translation_key}/").json()
    assert summary["comments_open"] is False


def test_link_to_a_comment_returns_its_thread(anon, page, ref, learner):
    top = add(learner, ref, "Top")
    replies = [add(learner, ref, f"Reply {n}", parent=top, age=50 - n) for n in range(5)]
    body = anon.get(f"/api/v1/comments/{replies[4].pk}/").json()
    assert body["id"] == top.pk
    assert len(body["replies"]) == 5


def test_link_to_a_hidden_comment_answers_404(anon, api, page, ref, learner):
    top = add(learner, ref, "Removed", state="hidden")
    assert anon.get(f"/api/v1/comments/{top.pk}/").status_code == 404
    assert api.get(f"/api/v1/comments/{top.pk}/").status_code == 200


def test_comments_of_unpublished_content_answer_404(anon, page, ref, learner):
    top = add(learner, ref)
    page.unpublish()
    assert anon.get(url(page)).status_code == 404
    assert anon.get(f"/api/v1/comments/{top.pk}/").status_code == 404
    assert Comment.objects.filter(pk=top.pk).exists()


def test_query_count_does_not_grow_with_the_discussion(
    anon, page, ref, learner, django_assert_max_num_queries
):
    for n in range(25):
        top = add(learner, ref, f"C{n}", age=100 - n)
        for m in range(4):
            add(learner, ref, f"R{m}", parent=top, age=50)
    anon.get(url(page))
    with django_assert_max_num_queries(16):
        assert len(anon.get(url(page)).json()["results"]) == 20
