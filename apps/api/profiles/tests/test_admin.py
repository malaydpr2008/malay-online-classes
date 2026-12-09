"""Slice 019 US4: Settings → Profile questions (Super Admin and Admin; research R9)."""

from __future__ import annotations

from typing import Any

import pytest
from auditlog.models import LogEntry
from django.contrib.auth import get_user_model
from wagtail.models import ModelLogEntry

from accounts import privacy, roles
from cms.tests.factories import staff_client
from profiles import selectors
from profiles.models import ProfileChoice, ProfileQuestion
from profiles.services import save_answers

pytestmark = pytest.mark.django_db

BASE = "/cms-admin/snippets/profiles/profilequestion/"


def form_data(question: ProfileQuestion | None = None, **fields: Any) -> dict[str, Any]:
    """What the edit form posts: the question's fields and its choices formset."""
    choices = list(question.choices.all()) if question else []
    data: dict[str, Any] = {
        "key": question.key if question else "",
        "kind": question.kind if question else "choice",
        "sort_order": question.sort_order if question else 90,
        "label_en": question.label_en if question else "",
        "label_hi": question.label_hi if question else "",
        "hint_en": question.hint_en if question else "",
        "hint_hi": question.hint_hi if question else "",
        "max_length": question.max_length if question else 120,
        "shown_if": question.shown_if_id or "" if question else "",
        "choices-TOTAL_FORMS": len(choices),
        "choices-INITIAL_FORMS": len(choices),
        "choices-MIN_NUM_FORMS": 0,
        "choices-MAX_NUM_FORMS": 1000,
    }
    if question and question.archived:
        data["archived"] = "on"
    for index, choice in enumerate(choices):
        data |= {
            f"choices-{index}-id": choice.pk,
            f"choices-{index}-key": choice.key,
            f"choices-{index}-label_en": choice.label_en,
            f"choices-{index}-label_hi": choice.label_hi,
            f"choices-{index}-ORDER": index + 1,
        }
        if choice.archived:
            data[f"choices-{index}-archived"] = "on"
    data |= fields
    return {key: value for key, value in data.items() if value is not None}


def add_choices(data: dict[str, Any], *rows: tuple[str, str, str]) -> dict[str, Any]:
    start = int(data["choices-TOTAL_FORMS"])
    for offset, (key, en, hi) in enumerate(rows):
        index = start + offset
        data |= {
            f"choices-{index}-key": key,
            f"choices-{index}-label_en": en,
            f"choices-{index}-label_hi": hi,
            f"choices-{index}-ORDER": index + 1,
        }
    data["choices-TOTAL_FORMS"] = start + len(rows)
    return data


@pytest.fixture
def admin():
    return staff_client("admin@example.com", roles.ADMIN)


def test_admin_lists_and_searches_the_questions(admin):
    page = admin.get(BASE).content.decode()
    assert "City / town" in page and "How did you hear about us?" in page
    found = admin.get(f"{BASE}?q=hear").content.decode()
    assert "How did you hear about us?" in found and "City / town" not in found


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER, roles.WRITER])
def test_other_staff_are_refused(role):
    client = staff_client(f"{role.lower().replace(' ', '-')}@example.com", role)
    assert client.get(BASE).status_code in (302, 403)
    assert client.get(f"{BASE}add/").status_code in (302, 403)


def test_admin_adds_a_question_with_hindi_and_it_reaches_members(admin):
    data = add_choices(
        form_data(key="board", label_en="Board", label_hi="बोर्ड"),
        ("cbse", "CBSE", "सीबीएसई"),
        ("rbse", "RBSE", "आरबीएसई"),
        ("other", "Other", "अन्य"),
    )
    response = admin.post(f"{BASE}add/", data)
    assert response.status_code == 302, response.content.decode()[:2000]
    board = ProfileQuestion.objects.get(key="board")
    assert [c.key for c in board.choices.all()] == ["cbse", "rbse", "other"]
    hindi = next(q for q in selectors.questions() if q.key == "board")
    assert hindi.label("hi") == "बोर्ड"
    assert [c.label for c in selectors.choices_for(hindi, "hi")] == ["सीबीएसई", "आरबीएसई", "अन्य"]
    assert ModelLogEntry.objects.filter(object_id=str(board.pk), action="wagtail.create").exists()
    assert LogEntry.objects.get_for_object(board).exists()


def test_key_and_kind_are_fixed_once_saved(admin):
    city = ProfileQuestion.objects.get(key="city")
    data = form_data(city, key="town", kind="choice", label_en="Town or village")
    assert admin.post(f"{BASE}edit/{city.pk}/", data).status_code == 302
    city.refresh_from_db()
    assert (city.key, city.kind, city.label_en) == ("city", "text", "Town or village")
    assert ModelLogEntry.objects.filter(object_id=str(city.pk), action="wagtail.edit").exists()


def test_a_saved_choice_keeps_its_key_and_is_archived_not_deleted(admin):
    i_am = ProfileQuestion.objects.get(key="i-am")
    renamed = form_data(i_am, **{"choices-0-key": "pupil"})
    page = admin.post(f"{BASE}edit/{i_am.pk}/", renamed)
    assert page.status_code == 200 and "can&#x27;t change once saved" in page.content.decode()
    removed = form_data(i_am, **{"choices-4-DELETE": "on"})
    page = admin.post(f"{BASE}edit/{i_am.pk}/", removed)
    assert (
        page.status_code == 200
        and ProfileChoice.objects.filter(question=i_am, key="other").exists()
    )
    archived = form_data(i_am, **{"choices-4-archived": "on"})
    assert admin.post(f"{BASE}edit/{i_am.pk}/", archived).status_code == 302
    assert ProfileChoice.objects.get(question=i_am, key="other").archived


def test_rewording_a_choice_changes_the_words_of_old_answers_not_the_key(admin):
    member = get_user_model().objects.create_user(email="m@x.com", password="x-Pass-12345")
    assert save_answers(member, {"i-am": ["teacher"]}) == {}
    i_am = ProfileQuestion.objects.get(key="i-am")
    data = form_data(i_am, **{"choices-2-label_en": "Teacher or tutor"})
    assert admin.post(f"{BASE}edit/{i_am.pk}/", data).status_code == 302
    export = privacy.export_payload(member)["profile_details"]
    assert export == [
        {
            "question": "I am a",
            "question_key": "i-am",
            "archived": False,
            "answer": "Teacher or tutor",
        }
    ]
    assert member.profile_answers.get().choices == ["teacher"]


def test_archiving_hides_the_question_from_members_and_keeps_answers(admin):
    member = get_user_model().objects.create_user(email="m@x.com", password="x-Pass-12345")
    assert save_answers(member, {"city": "Dungarpur"}) == {}
    city = ProfileQuestion.objects.get(key="city")
    assert admin.post(f"{BASE}edit/{city.pk}/", form_data(city, archived="on")).status_code == 302
    assert "city" not in [q.key for q in selectors.questions()]
    export = privacy.export_payload(member)["profile_details"]
    assert export[0]["archived"] is True and export[0]["answer"] == "Dungarpur"


@pytest.mark.parametrize("role", [roles.ADMIN, roles.SUPER_ADMIN])
def test_nobody_can_delete_a_question(role):
    client = staff_client(f"{role.lower().replace(' ', '-')}@example.com", role)
    school = ProfileQuestion.objects.get(key="school")
    assert client.get(f"{BASE}delete/{school.pk}/").status_code in (302, 403)
    assert client.post(f"{BASE}delete/{school.pk}/").status_code in (302, 403)
    assert ProfileQuestion.objects.filter(key="school").exists()
    assert f"{BASE}delete/{school.pk}/" not in client.get(BASE).content.decode()
