"""US3: a learner suggests a question and follows it (FR-010, FR-011, FR-014 to FR-016)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from cms.models import SiteSettings
from courses.tests.factories import subject
from qa.models import QuestionSuggestion

from .factories import learner, question, suggestion

pytestmark = pytest.mark.django_db
URL = "/api/v1/me/question-suggestions/"
TITLE = "How do I add two fractions with different denominators?"


def submit(client, **body):
    return client.post(URL, {"title": TITLE, **body}, format="json")


def test_submit_and_see_it_as_new(pages, api):
    maths = subject()
    response = submit(api, details="Like 1/2 + 1/3", subject=maths.slug, credit_consent=True)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "new" and data["subject"]["slug"] == maths.slug
    assert data["credit_consent"] is True
    assert response["Cache-Control"] == "no-store"
    listed = api.get(URL).json()
    assert [row["id"] for row in listed["results"]] == [data["id"]]
    assert any(choice["value"] == maths.slug for choice in listed["subjects"])
    assert listed["your_name"] == "Priya S."


def test_language_is_recorded(pages, api):
    data = api.post(f"{URL}?locale=hi", {"title": TITLE}, format="json").json()
    assert QuestionSuggestion.objects.get(pk=data["id"]).language == "hi"


def test_anonymous_is_refused(pages, anon):
    assert submit(anon).status_code in (401, 403)
    assert anon.get(URL).status_code in (401, 403)


@pytest.mark.parametrize(
    ("body", "field"),
    [({"title": "Too short"}, "title"), ({"title": "x" * 151}, "title"),
     ({"details": "x" * 1501}, "details")],
)  # fmt: skip
def test_lengths_are_checked(pages, api, body, field):
    response = submit(api, **body)
    assert response.status_code == 400
    assert field in response.json()


def test_text_is_cleaned(pages, api):
    data = submit(api, title=f"  {TITLE}​\u0007  ", details="Line one\r\nLine two").json()
    assert data["title"] == TITLE
    assert data["details"] == "Line one\nLine two"


def test_a_repeat_within_ten_minutes_returns_the_same(pages, api):
    first = submit(api).json()
    again = submit(api, title=TITLE.upper())
    assert again.status_code == 200 and again.json()["id"] == first["id"]
    QuestionSuggestion.objects.update(created_at=timezone.now() - timedelta(minutes=11))
    assert submit(api).status_code == 201


def test_three_a_day(pages, api):
    for n in range(3):
        assert submit(api, title=f"{TITLE} ({n})").status_code == 201
    assert submit(api, title=f"{TITLE} (4)").status_code == 429


def test_listed_words_are_flagged_not_held(pages, api):
    settings = SiteSettings.load()
    settings.blocked_words = "stupid"
    settings.save()
    data = submit(api, details="This stupid topic").json()
    row = QuestionSuggestion.objects.get(pk=data["id"])
    assert row.flagged_words == ["stupid"]
    assert data["status"] == "new" and "flagged_words" not in data


def test_withdraw_only_while_new(pages, api, user):
    row = suggestion(user)
    response = api.post(f"{URL}{row.pk}/withdraw/")
    assert response.status_code == 200 and response.json()["status"] == "withdrawn"
    accepted = suggestion(user, title="Why is the sky blue in the day?", status="accepted")
    assert api.post(f"{URL}{accepted.pk}/withdraw/").status_code == 409


def test_credit_can_change_but_nothing_else(pages, api, user):
    row = suggestion(user)
    body = {"credit_consent": True, "title": "Changed it all"}
    assert api.patch(f"{URL}{row.pk}/", body, format="json").status_code == 200
    row.refresh_from_db()
    assert row.credit_consent is True and row.title != "Changed it all"


def test_other_peoples_suggestions_are_not_found(pages, api):
    theirs = suggestion(learner("ravi@example.com", "Ravi Kumar"))
    body = {"credit_consent": True}
    assert api.patch(f"{URL}{theirs.pk}/", body, format="json").status_code == 404
    assert api.post(f"{URL}{theirs.pk}/withdraw/").status_code == 404
    assert api.get(URL).json()["results"] == []


def test_declined_shows_reason_note_and_public_link_only(pages, api, user):
    answer = question()
    row = suggestion(user, status="declined", decline_reason="duplicate",
                     staff_note="See this one", question=answer)  # fmt: skip
    data = api.get(URL).json()["results"][0]
    assert data["decline_reason"] == "duplicate" and data["staff_note"] == "See this one"
    assert data["question"]["path"] == f"/answers/{answer.slug}"
    answer.unpublish()
    assert api.get(URL).json()["results"][0]["question"] is None
    row.status = "new"
    row.save()
    data = api.get(URL).json()["results"][0]
    assert data["decline_reason"] is None and data["staff_note"] is None


def test_paging(pages, api, user):
    for n in range(23):
        suggestion(user, title=f"Question number {n} about maths")
    first = api.get(URL).json()
    assert len(first["results"]) == 20 and first["next"]
    second = api.get(URL, {"cursor": first["next"]}).json()
    assert len(second["results"]) == 3 and second["next"] is None
