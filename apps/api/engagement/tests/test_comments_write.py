"""Writing comments: two levels, edit window, duplicates, limits (FR-007 to FR-009, FR-012)."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from courses.models import LessonPage
from courses.tests.factories import course, site
from engagement.models import Comment
from engagement.views import CommentWriteThrottle

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


def url(page, kind="course"):
    return f"/api/v1/engagement/{kind}/{page.translation_key}/comments/"


def post(client, page, text="A useful thought", **extra):
    return client.post(url(page), {"text": text, **extra}, format="json")


def backdate(comment_id, minutes=0, seconds=0):
    Comment.objects.filter(pk=comment_id).update(
        created_at=timezone.now() - timedelta(minutes=minutes, seconds=seconds)
    )


def test_post_a_comment(api, learner, page):
    response = post(api, page)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "visible"
    assert body["text"] == "A useful thought"
    assert body["author"] == {"name": "Priya S.", "is_instructor": False}
    assert body["viewer"]["mine"] is True and body["viewer"]["can_edit"] is True


def test_anonymous_cannot_post(anon, page):
    assert post(anon, page).status_code in (401, 403)
    assert Comment.objects.count() == 0


def test_lesson_comments(api, page):
    lesson = LessonPage.objects.descendant_of(page).get()
    response = api.post(url(lesson, "lesson"), {"text": "On the lesson"}, format="json")
    assert response.status_code == 201


def test_reply_to_a_reply_joins_the_top_level_comment(api, api_other, page):
    top = post(api, page).json()["id"]
    reply = post(api_other, page, "A reply", parent=top).json()
    assert reply["parent"] == top
    nested = post(api, page, "A reply to the reply", parent=reply["id"]).json()
    assert nested["parent"] == top


@pytest.mark.parametrize("state", ["hidden", "held", "deleted"])
def test_cannot_reply_to_an_unavailable_comment(api, other, page, state):
    top = post(api, page).json()["id"]
    Comment.objects.filter(pk=top).update(state=state, text="" if state == "deleted" else "x")
    response = post(api, page, "A reply", parent=top)
    assert response.status_code == 409
    assert response.json()["code"] == "parent_unavailable"


def test_cannot_reply_across_content(api, page):
    other_page = course("Other", "other-course", chapters=1, lessons=1, resource_lesson=False)
    top = post(api, other_page).json()["id"]
    assert post(api, page, "A reply", parent=top).status_code == 409


@pytest.mark.parametrize("text", ["", "   \n  ", "x" * 2001, "​‮"])
def test_invalid_text_is_refused(api, page, text):
    response = post(api, page, text)
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_text"


def test_text_is_plain_and_cleaned(api, page):
    body = post(api, page, "  <b>bold</b> ‮good\r\nline  ").json()
    assert body["text"] == "<b>bold</b> good\nline"


def test_hindi_joiners_survive(api, page):
    text = "क्‍ष"
    assert post(api, page, text).json()["text"] == text


def test_double_submission_makes_one_comment(api, page):
    first = post(api, page)
    second = post(api, page)
    assert (first.status_code, second.status_code) == (201, 200)
    assert second.json()["id"] == first.json()["id"]
    assert Comment.objects.count() == 1


def test_same_text_after_a_minute_is_a_new_comment(api, page):
    first = post(api, page).json()["id"]
    backdate(first, seconds=61)
    assert post(api, page).status_code == 201


def test_edit_within_the_window(api, page):
    pk = post(api, page).json()["id"]
    backdate(pk, minutes=14, seconds=59)
    response = api.patch(f"/api/v1/comments/{pk}/", {"text": "Corrected"}, format="json")
    assert response.status_code == 200
    assert response.json()["text"] == "Corrected"
    assert response.json()["edited"] is True


def test_edit_after_the_window_is_refused(api, page):
    pk = post(api, page).json()["id"]
    backdate(pk, minutes=15, seconds=1)
    response = api.patch(f"/api/v1/comments/{pk}/", {"text": "Corrected"}, format="json")
    assert response.status_code == 403
    assert response.json()["code"] == "edit_window_over"
    assert Comment.objects.get(pk=pk).text == "A useful thought"


def test_only_the_author_edits_or_deletes(api, api_other, page):
    pk = post(api, page).json()["id"]
    assert (
        api_other.patch(f"/api/v1/comments/{pk}/", {"text": "x"}, format="json").status_code == 403
    )
    assert api_other.delete(f"/api/v1/comments/{pk}/").status_code == 403


def test_delete_without_replies_removes_the_row(api, page):
    pk = post(api, page).json()["id"]
    assert api.delete(f"/api/v1/comments/{pk}/").status_code == 204
    assert not Comment.objects.filter(pk=pk).exists()


def test_delete_with_replies_erases_text_and_keeps_the_thread(api, api_other, page):
    pk = post(api, page, "Private thought").json()["id"]
    post(api_other, page, "A reply", parent=pk)
    assert api.delete(f"/api/v1/comments/{pk}/").status_code == 204
    row = Comment.objects.get(pk=pk)
    assert row.state == "deleted" and row.text == ""


def test_last_reply_gone_removes_a_deleted_parent(api, api_other, page):
    pk = post(api, page).json()["id"]
    reply = post(api_other, page, "A reply", parent=pk).json()["id"]
    api.delete(f"/api/v1/comments/{pk}/")
    api_other.delete(f"/api/v1/comments/{reply}/")
    assert Comment.objects.count() == 0


def test_delete_after_the_edit_window_is_allowed(api, page):
    pk = post(api, page).json()["id"]
    backdate(pk, minutes=60)
    assert api.delete(f"/api/v1/comments/{pk}/").status_code == 204


def test_closed_comments_refuse_posts(api, page):
    post(api, page, "Before closing")
    page.allow_comments = False
    page.save()
    response = post(api, page, "After closing")
    assert response.status_code == 403
    assert response.json()["code"] == "comments_closed"


def test_non_public_content_answers_404(api, page):
    page.unpublish()
    assert post(api, page).status_code == 404


def test_sixth_post_in_a_minute_is_refused(api, page):
    with patch.object(CommentWriteThrottle, "THROTTLE_RATES", {"comment_write": "5/min"}):
        for n in range(5):
            assert post(api, page, f"Comment {n}").status_code == 201
        assert post(api, page, "One too many").status_code == 429


def test_write_throttle_scope():
    assert CommentWriteThrottle.scope == "comment_write"
