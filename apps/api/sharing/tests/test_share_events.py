"""Anonymous share events (slice 008 US4, FR-013 to FR-015, contracts/sharing-api.md)."""

from __future__ import annotations

import uuid
from unittest.mock import patch

import pytest
from django.middleware.csrf import _get_new_csrf_string
from django.test import Client
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from courses.public import public_lessons
from courses.tests.factories import course
from courses.tests.test_paths_api import make_path
from qa.tests.factories import answers_site, learner, question
from sharing.models import ShareEvent

pytestmark = pytest.mark.django_db
URL = "/api/v1/share-events/"


@pytest.fixture
def algebra():
    answers_site()
    return course()


def share(client, **fields):
    return client.post(URL, fields, format="json")


def test_a_visitor_share_is_recorded_with_its_campaign(algebra):
    key = str(algebra.translation_key)
    response = share(APIClient(), kind="course", key=key, channel="whatsapp", language="hi")
    assert response.status_code == 204
    event = ShareEvent.objects.get()
    assert (event.kind, str(event.key), event.channel, event.language) == (
        "course",
        key,
        "whatsapp",
        "hi",
    )
    assert event.campaign == "courses/algebra-basics"


def test_lessons_paths_and_questions(algebra):
    lesson = public_lessons(algebra)[0]
    path = make_path([algebra])
    q = question()
    client = APIClient()
    for kind, key, campaign in (
        ("lesson", lesson.translation_key, f"courses/algebra-basics/{lesson.slug}"),
        ("path", path.translation_key, "paths/class-10-maths"),
        ("question", q.translation_key, f"answers/{q.slug}"),
    ):
        response = share(client, kind=kind, key=str(key), channel="copy", language="en")
        assert response.status_code == 204, kind
        assert ShareEvent.objects.filter(kind=kind).get().campaign == campaign


def test_a_signed_in_learner_needs_the_csrf_token(algebra):
    user = learner()
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    body = {
        "kind": "course",
        "key": str(algebra.translation_key),
        "channel": "native",
        "language": "en",
    }
    assert client.post(URL, body, content_type="application/json").status_code == 403
    token = _get_new_csrf_string()
    client.cookies["csrftoken"] = token
    response = client.post(URL, body, content_type="application/json", HTTP_X_CSRFTOKEN=token)
    assert response.status_code == 204
    assert not hasattr(ShareEvent, "user")  # never linked to the person


@pytest.mark.parametrize(
    "field,value",
    [("kind", "page"), ("channel", "email"), ("language", "fr"), ("key", "not-a-uuid")],
)
def test_invalid_values_are_400(algebra, field, value):
    body = {
        "kind": "course",
        "key": str(algebra.translation_key),
        "channel": "copy",
        "language": "en",
    }
    response = share(APIClient(), **{**body, field: value})
    assert (response.status_code, response.json()) == (400, {"code": "invalid"})
    assert not ShareEvent.objects.exists()


def test_non_public_content_is_404(algebra):
    draft = course(title="Draft", slug="draft", publish=False)
    for kind, key in (("course", draft.translation_key), ("lesson", uuid.uuid4())):
        response = share(APIClient(), kind=kind, key=str(key), channel="copy", language="en")
        assert response.status_code == 404
    assert not ShareEvent.objects.exists()


def test_floods_are_throttled(algebra):
    body = {
        "kind": "course",
        "key": str(algebra.translation_key),
        "channel": "copy",
        "language": "en",
    }
    client = APIClient()
    with patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"share": "2/min"}):
        codes = [share(client, **body).status_code for _ in range(3)]
    assert codes == [204, 204, 429]
    assert ShareEvent.objects.count() == 2


def test_no_personal_data_is_stored():
    fields = {field.name for field in ShareEvent._meta.get_fields()}
    assert fields == {"id", "kind", "key", "channel", "language", "campaign", "created_at"}
