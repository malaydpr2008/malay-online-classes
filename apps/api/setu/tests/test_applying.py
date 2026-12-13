"""US1: an institute applies and the owner decides (FR-001 to FR-007)."""

from __future__ import annotations

import io
from datetime import timedelta
from typing import Any

import pytest
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from setu import papers, services, tasks
from setu.models import Institute, Paper, Record, SetuSettings
from telegram import fake
from telegram.models import TelegramAccount

from .conftest import APPLICATIONS, FORM, HOME, api, chat_of, make, make_owner, make_staff, photo

pytestmark = pytest.mark.django_db
Status = Institute.Status


def send(user: Any, **changes: Any) -> Any:
    return api(user).post(APPLICATIONS, {**FORM, "paper": photo(), **changes}, format="multipart")


def test_an_application_waits_and_the_owner_is_alerted(django_capture_on_commit_callbacks):
    owner, ravi = make_owner(), make_staff()
    with django_capture_on_commit_callbacks(execute=True):
        response = send(ravi)
    assert response.status_code == 201, response.json()
    institute = Institute.objects.get()
    assert response.json() == {"slug": "ravi-coaching"} and institute.slug == "ravi-coaching"
    assert institute.status == Status.WAITING and institute.phone == "+919876543210"
    said = fake.texts(chat_of(owner))[-1]
    assert "Ravi Coaching" in said and f"/cms-admin/setu/{institute.pk}/" in said
    assert [(m.to, m.subject) for m in mail.outbox] == [
        ([owner.email], "New institute for Shreeji Tutorials: Ravi Coaching")
    ]
    body = api(ravi).get(HOME).json()
    assert body["may_apply"] is True and body["telegram"] is True
    assert [(row["slug"], row["status"], row["roles"]) for row in body["institutes"]] == [
        ("ravi-coaching", "waiting", [])
    ]
    # nothing is open before the owner decides
    assert api(ravi).get(f"{HOME}institutes/ravi-coaching/").status_code == 404


def test_without_telegram_nobody_can_apply():
    ravi = make_staff(telegram=False)
    assert api(ravi).get(HOME).json()["telegram"] is False
    response = send(ravi)
    assert response.status_code == 409 and response.json() == {"code": "telegram_missing"}
    blocked = make_staff()
    TelegramAccount.objects.filter(user=blocked).update(blocked_at=timezone.now())
    assert send(blocked).json() == {"code": "telegram_missing"}


def test_only_our_staff_until_the_owner_opens_it():
    member = make()
    me = api(member).get("/api/v1/me/").json()
    assert me["setu_available"] is False
    assert api(member).get(HOME).json() == {
        "may_apply": False,
        "telegram": True,
        "institutes": [],
    }
    assert send(member).status_code == 404
    SetuSettings.objects.update_or_create(defaults={"open_to_members": True})
    assert api(member).get("/api/v1/me/").json()["setu_available"] is True
    assert send(member).status_code == 201


def test_who_may_apply_may_also_connect_telegram():
    """Telegram is still for staff only; an institute's people need it all the same (R5)."""
    member = make(telegram=False)
    code = "/api/v1/me/telegram/code/"
    assert api(member).post(code, {"consent": True}, format="json").status_code == 404
    SetuSettings.objects.update_or_create(defaults={"open_to_members": True})
    assert api(member).post(code, {"consent": True}, format="json").status_code == 201


def test_one_waiting_application_per_person():
    ravi = make_staff()
    assert send(ravi).status_code == 201
    assert send(ravi, name="Second").json() == {"code": "already_waiting"}
    assert Institute.objects.count() == 1


def test_the_same_name_gets_another_address_and_a_hindi_name_english_letters():
    assert send(make_staff()).json()["slug"] == "ravi-coaching"
    assert send(make_staff()).json()["slug"] == "ravi-coaching-2"
    hindi = send(make_staff(), name="रवि कोचिंग").json()["slug"]
    assert hindi.isascii() and hindi
    assert send(make_staff(), name="Apply").json()["slug"] == "apply-2"  # /institute/apply is ours


@pytest.mark.parametrize("field", [*FORM, "paper"])
def test_every_field_is_needed(field):
    response = send(make_staff(), **{field: ""})
    assert response.status_code == 400 and list(response.json()) == [field]


def test_a_wrong_phone_is_refused():
    assert list(send(make_staff(), phone="12345").json()) == ["phone"]


def test_the_owner_approves(django_capture_on_commit_callbacks):
    owner, ravi = make_owner(), make_staff(preferred_language="hi")
    send(ravi)
    with django_capture_on_commit_callbacks(execute=True):
        services.approve(Institute.objects.get(), owner)
    assert "मंज़ूरी" in fake.texts(chat_of(ravi))[-1]
    assert "/hi/institute/work/ravi-coaching" in fake.texts(chat_of(ravi))[-1]
    assert mail.outbox[-1].to == [ravi.email]
    body = api(ravi).get(HOME).json()["institutes"]
    assert [(row["status"], row["roles"]) for row in body] == [("approved", ["head"])]
    assert api(ravi).get(f"{HOME}institutes/ravi-coaching/").json()["gate"] == "open"
    with pytest.raises(services.Refused, match="already_decided"):
        services.approve(Institute.objects.get(), owner)
    ravi.refresh_from_db()
    assert Record.Action.APPROVED in set(
        Record.objects.of(Institute.objects.get()).values_list("action", flat=True)
    )


def test_declined_with_a_reason_corrected_and_sent_again(django_capture_on_commit_callbacks):
    owner, ravi = make_owner(), make_staff()
    send(ravi)
    institute = Institute.objects.get()
    with pytest.raises(services.Refused, match="reason_missing"):
        services.decline(institute, owner, "")
    with django_capture_on_commit_callbacks(execute=True):
        services.decline(institute, owner, "The photo is dark.")
    assert "The photo is dark." in fake.texts(chat_of(ravi))[-1]
    row = api(ravi).get(HOME).json()["institutes"][0]
    assert (row["status"], row["reason"]) == ("declined", "The photo is dark.")

    url = f"{APPLICATIONS}ravi-coaching/"
    assert api(ravi).get(url).json() == {**FORM, "phone": "+919876543210"}
    assert api(make_staff()).get(url).status_code == 404
    before = bytes(Paper.objects.of(institute).get().content)
    with django_capture_on_commit_callbacks(execute=True):
        again = api(ravi).put(url, {**FORM, "city": "Indore"}, format="multipart")
    assert again.status_code == 200, again.json()
    institute.refresh_from_db()
    assert (institute.status, institute.reason, institute.city) == ("waiting", "", "Indore")
    assert bytes(Paper.objects.of(institute).get().content) == before  # none sent: the old one
    assert len([m for m in mail.outbox if m.to == [owner.email]]) == 1  # alerted again
    services.approve(institute, owner)
    assert api(ravi).put(url, FORM, format="multipart").status_code == 404


def test_nobody_is_left_to_lead_it():
    owner, ravi = make_owner(), make_staff()
    send(ravi)
    ravi.delete()
    with pytest.raises(services.Refused, match="applicant_gone"):
        services.approve(Institute.objects.get(), owner)


# ── The paper ────────────────────────────────────────────────────────────────────────────────


def test_a_photo_is_drawn_again_without_its_place():
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"
    exif.get_ifd(0x8825)[1] = "N"
    content, kind = papers.read(photo(exif=exif))
    kept = Image.open(io.BytesIO(content))
    assert kind == "image/jpeg" and max(kept.size) == papers.LONGEST_SIDE
    assert not dict(kept.getexif())


def test_a_pdf_stays_as_it_is_and_anything_else_is_refused():
    pdf = SimpleUploadedFile("paper.pdf", b"%PDF-1.7 registration")
    assert papers.read(pdf) == (b"%PDF-1.7 registration", "application/pdf")
    page = SimpleUploadedFile("paper.jpg", b"<script>alert(1)</script>")
    assert send(make_staff(), paper=page).json() == {"paper": ["not_readable"]}
    big = SimpleUploadedFile("paper.pdf", b"%PDF-" + b"0" * papers.MAX_BYTES)
    assert send(make_staff(), paper=big).json() == {"paper": ["too_large"]}


def test_papers_and_declined_applications_go_after_90_days():
    owner = make_owner()
    send(make_staff())
    send(make_staff())
    approved, declined = Institute.objects.order_by("pk")
    services.approve(approved, owner)
    services.decline(declined, owner, "Not real")
    tasks.purge()
    assert Institute.objects.count() == 2 and Paper.objects.of(approved).exists()
    long_ago = timezone.now() - timedelta(days=91)
    Institute.objects.update(decided_at=long_ago)
    tasks.purge()
    assert Institute.objects.get() == approved
    assert not Paper.objects.of(approved).exists()
