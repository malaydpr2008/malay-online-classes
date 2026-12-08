"""US4: Questions get the slice 006 likes and discussion (FR-018, SC-006, research R11)."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core import mail
from django.urls import reverse

from accounts import roles
from cms.tests.factories import staff_client
from engagement import targets
from engagement.models import Comment, Like, Report
from qa.models import QuestionPage

from .factories import question, translate_question

pytestmark = pytest.mark.django_db


def give_likes(page, count):
    users = get_user_model()
    content_type = ContentType.objects.get_for_model(QuestionPage)
    for n in range(count):
        user = users.objects.create_user(email=f"fan{n}@example.com", password="x-Pass-12345")
        Like.objects.create(user=user, content_type=content_type, object_id=page.pk)


def base(page):
    return f"/api/v1/engagement/question/{page.translation_key}/"


def test_question_kind_resolves_to_the_english_page(pages):
    page = question()
    hi = translate_question(page)
    found = targets.resolve("question", hi.translation_key)
    assert found is not None and found.page.pk == page.pk
    assert found.course is None and found.path == f"/answers/{page.slug}"
    page.unpublish()  # slice 018d: the live Hindi version stands in, likes stay on the anchor
    found = targets.resolve("question", page.translation_key)
    assert found is not None and found.page.pk == hi.pk and found.object_id == page.pk
    hi.unpublish()
    assert targets.resolve("question", page.translation_key) is None


def test_threshold_applies_to_questions_and_their_cards(pages, anon):
    page = question()
    give_likes(page, 24)
    assert anon.get(base(page)).json()["like_count"] is None
    assert anon.get("/api/v1/questions/").json()["results"][0]["like_count"] is None
    content_type = ContentType.objects.get_for_model(QuestionPage)
    user = get_user_model().objects.create_user(email="last@example.com", password="x-Pass-1")
    Like.objects.create(user=user, content_type=content_type, object_id=page.pk)
    assert anon.get(base(page)).json()["like_count"] == 25
    assert anon.get(f"/api/v1/questions/{page.slug}/").json()["like_count"] == 25


def test_comment_reply_and_report(pages, api, user, django_capture_on_commit_callbacks):
    page = question()
    with django_capture_on_commit_callbacks(execute=True):
        top = api.post(f"{base(page)}comments/", {"text": "Great answer"}, format="json")
    assert top.status_code == 201
    assert mail.outbox == []  # Questions have no instructor to email
    reply = api.post(f"{base(page)}comments/", {"text": "Thanks", "parent": top.json()["id"]},
                     format="json")  # fmt: skip
    assert reply.status_code == 201
    from rest_framework.test import APIClient

    other = APIClient()
    other.force_authenticate(get_user_model().objects.create_user(email="o@x.com", password="x"))
    report = other.post(f"/api/v1/comments/{top.json()['id']}/report/", {"reason": "spam"},
                        format="json")  # fmt: skip
    assert report.status_code in (200, 201)
    assert Report.objects.filter(comment_id=top.json()["id"]).exists()


def test_reported_comment_is_in_the_queue_labelled_as_a_question(pages, user):
    page = question()
    content_type = ContentType.objects.get_for_model(QuestionPage)
    comment = Comment.objects.create(
        author=user, text="Bad words", content_type=content_type, object_id=page.pk
    )
    reporter = get_user_model().objects.create_user(email="r@x.com", password="x")
    Report.objects.create(comment=comment, reporter=reporter, reason="abuse")
    client = staff_client("reviewer@x.com", roles.REVIEWER)
    html = client.get(reverse("wagtailsnippets_engagement_commentforreview:list")).content.decode()
    assert "Bad words" in html and "Question: " in html and page.title in html


def test_closed_comments_stay_readable(pages, api, anon, user):
    page = question()
    content_type = ContentType.objects.get_for_model(QuestionPage)
    Comment.objects.create(author=user, text="Kept", content_type=content_type, object_id=page.pk)
    page.allow_comments = False
    page.save_revision().publish()
    assert anon.get(base(page)).json()["comments_open"] is False
    assert "Kept" in str(anon.get(f"{base(page)}comments/").json())
    refused = api.post(f"{base(page)}comments/", {"text": "New"}, format="json")
    assert refused.status_code == 403


def test_language_versions_share_one_discussion(pages, api):
    page = question()
    hi = translate_question(page)
    api.put(f"/api/v1/me/likes/question/{hi.translation_key}/")
    assert api.get(base(page)).json()["liked"] is True


def test_deleting_a_question_removes_its_likes_and_comments(pages, user):
    page = question()
    content_type = ContentType.objects.get_for_model(QuestionPage)
    ref = {"content_type": content_type, "object_id": page.pk}
    Like.objects.create(user=user, **ref)
    Comment.objects.create(author=user, text="Hello", **ref)
    page.delete()
    assert not Like.objects.filter(**ref).exists()
    assert not Comment.objects.filter(**ref).exists()
