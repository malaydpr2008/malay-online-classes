"""Likes and comments on articles (T034, T035): slice 006 rules with the kind `article`."""

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from rest_framework.test import APIClient

from blog.tests.factories import article, author, translate
from engagement import targets
from engagement.models import Comment

pytestmark = pytest.mark.django_db


def person(email, name="Priya Sharma", **fields):
    return get_user_model().objects.create_user(
        email=email, password="x-Pass-12345", full_name=name, **fields
    )


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def comment(client, page, text="A good article"):
    url = f"/api/v1/engagement/article/{page.translation_key}/comments/"
    return client.post(url, {"text": text}, format="json")


def test_like_and_unlike_an_article(pages):
    page = article("Liked", "liked-one")
    reader = client_for(person("reader@example.com"))
    url = f"/api/v1/me/likes/article/{page.translation_key}/"
    assert reader.put(url).json()["liked"] is True
    assert reader.delete(url).json()["liked"] is False


def test_a_hindi_only_article_is_a_target(pages):
    page = article("केवल हिंदी", "hindi-only", language="hi")
    target = targets.resolve(targets.ARTICLE, page.translation_key)
    assert target is not None and target.page.pk == page.pk
    assert target.path == "/hi/blog/hindi-only" and target.course is None


def test_drafts_are_not_targets(pages):
    page = article("Draft", "draft-one", publish=False)
    reader = client_for(person("reader@example.com"))
    assert reader.put(f"/api/v1/me/likes/article/{page.translation_key}/").status_code == 404


def test_like_count_is_hidden_below_the_threshold(pages):
    page = article("Counted", "counted-one")
    for n in range(3):
        client_for(person(f"r{n}@example.com")).put(
            f"/api/v1/me/likes/article/{page.translation_key}/"
        )
    data = APIClient().get("/api/v1/blog/articles/counted-one/").json()
    assert data["like_count"] is None


def test_signed_in_readers_comment_and_comments_can_be_closed(pages):
    page = article("Discussed", "discussed-one")
    reader = client_for(person("reader@example.com"))
    assert comment(reader, page).status_code == 201
    listed = APIClient().get(f"/api/v1/engagement/article/{page.translation_key}/comments/")
    assert listed.json()["results"][0]["text"] == "A good article"
    assert comment(APIClient(), page).status_code in (401, 403)
    closed = article("Closed", "closed-one", allow_comments=False)
    assert comment(reader, closed).status_code >= 400


def test_moderators_see_the_article(pages):
    page = article("Moderated", "moderated-one")
    pk = comment(client_for(person("reader@example.com")), page).json()["id"]
    assert targets.page_of(Comment.objects.get(pk=pk)).pk == page.pk


def test_linked_authors_get_the_email_in_their_language(pages, django_capture_on_commit_callbacks):
    writer = person("writer@example.com", "Asha Verma", preferred_language="hi")
    page = article("Both", "both-languages", authors=(author("Asha", "asha-linked", user=writer),))
    translate(page, title="दोनों")
    with django_capture_on_commit_callbacks(execute=True):
        pk = comment(client_for(person("reader@example.com")), page).json()["id"]
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["writer@example.com"]
    assert mail.outbox[0].subject == "दोनों पर नई टिप्पणी"
    assert f"{settings.SITE_URL}/hi/blog/both-languages#comment-{pk}" in mail.outbox[0].body


def test_guest_authors_and_self_comments_send_nothing(pages, django_capture_on_commit_callbacks):
    writer = person("writer@example.com", "Asha Verma")
    guest = article("Guest", "guest-one", authors=(author("Guest", "guest-author"),))
    own = article("Own", "own-one", authors=(author("Asha", "asha-linked", user=writer),))
    with django_capture_on_commit_callbacks(execute=True):
        comment(client_for(person("reader@example.com")), guest)
        comment(client_for(writer), own)
    assert mail.outbox == []
