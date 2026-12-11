"""US5: the public page, from the first word to the owner's check."""

from __future__ import annotations

import io
from datetime import timedelta
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from accounts import roles
from cms.tests.factories import staff_client
from setu import pages
from setu.models import Institute, PagePicture, PublicPage, Record
from telegram import fake

from .conftest import HOME, api, chat_of, course_in, inside, make, make_owner, open_institute, photo

pytestmark = pytest.mark.django_db
ADMIN = "/cms-admin/setu/"


@pytest.fixture
def manager():
    return make("Nisha Page")


@pytest.fixture
def institute(manager):
    return open_institute((make("Asha"), ["head"]), (manager, ["page_manager"]))


def words(**more: Any) -> dict[str, Any]:
    return {**pages.EMPTY, "about": "We teach since 1998.", **more}


def put(client: Any, institute: Institute, **more: Any) -> Any:
    return client.put(inside(institute, "page/"), words(**more), format="json")


def upload(client: Any, institute: Institute, kind: str = "picture", file: Any = None) -> Any:
    body = {"kind": kind, "file": file or photo((2600, 1300))}
    return client.post(inside(institute, "page/pictures/"), body, format="multipart")


def visit(institute: Institute) -> Any:
    return APIClient().get(f"{HOME}open/{institute.slug}/").json().get("page")


def owner_page(institute: Institute) -> tuple[Any, str]:
    return staff_client("owner@example.com", roles.SUPER_ADMIN), f"{ADMIN}{institute.pk}/"


def test_from_the_first_word_to_everybody(institute, manager, django_capture_on_commit_callbacks):
    client, boss = api(manager), make_owner()
    empty = client.get(inside(institute, "page/")).json()
    assert (empty["state"], empty["public"], empty["content"]["about"]) == ("draft", False, "")
    assert client.post(inside(institute, "page/send/")).json() == {"code": "page_empty"}

    logo = upload(client, institute, "logo", photo((900, 900))).json()
    picture = upload(client, institute).json()
    assert (logo["width"], picture["width"], picture["height"]) == (480, 1280, 640)
    saved = put(
        client,
        institute,
        whatsapp="98765 43210",
        logo=logo["id"],
        pictures=[{"id": picture["id"], "text": "Our classroom"}],
        teachers=[{"name": "Ravi Verma", "teaches": "Maths"}],
        teachers_agreed=True,
    ).json()
    assert saved["content"]["whatsapp"] == "+919876543210"
    assert saved["shown"]["pictures"][0]["text"] == "Our classroom"
    assert visit(institute) is None
    public = f"{HOME}open/{institute.slug}/pictures/{picture['id']}/"
    assert APIClient().get(public).status_code == 404

    with django_capture_on_commit_callbacks(execute=True):
        assert client.post(inside(institute, "page/send/")).json()["state"] == "waiting"
        client.post(inside(institute, "page/send/"))  # twice: the owner reads it once
    assert sum("public page for your check" in text for text in fake.texts(chat_of(boss))) == 1

    owner, address = owner_page(institute)
    assert "Check the page" in owner.get(ADMIN).content.decode()
    assert "Pages of institutes to check" in owner.get("/cms-admin/").content.decode()
    shown = owner.get(address).content.decode()
    for word in ("We teach since 1998.", "Ravi Verma (Maths)", "Our classroom"):
        assert word in shown
    seen = owner.get(f"{address}pictures/{picture['id']}/")
    assert seen["Content-Type"] == "image/jpeg"
    version = PublicPage.objects.of(institute).get().version
    with django_capture_on_commit_callbacks(execute=True):
        owner.post(address, {"action": "publish", "version": version})
    assert "is public now" in fake.texts(chat_of(manager))[-1]

    page = visit(institute)
    assert (page["about"], page["phone"]) == ("We teach since 1998.", institute.phone)
    got = APIClient().get(public)
    assert (got.status_code, got["Cache-Control"]) == (200, "public, max-age=3600")
    assert Image.open(io.BytesIO(got.content)).size == (1280, 640)
    done = Record.objects.of(institute).values_list("action", flat=True)
    assert {"page_sent", "page_published"} <= set(done)


def published(institute: Institute, **more: Any) -> None:
    boss = make_owner()
    pages.save(institute, words(**more))
    page = pages.send(institute, boss)
    pages.publish(institute, boss, page.version)


def test_a_change_waits_and_the_old_page_stays(institute, manager):
    published(institute)
    client = api(manager)
    assert client.post(inside(institute, "page/send/")).json() == {"code": "page_unchanged"}
    changed = put(client, institute, about="New words").json()
    assert (changed["state"], changed["public"]) == ("draft", True)
    assert visit(institute)["about"] == "We teach since 1998."
    # the address is always the one of today
    Institute.objects.filter(pk=institute.pk).update(address="New road 1")
    assert visit(institute)["address"] == "New road 1"


def test_the_owner_never_publishes_what_they_have_not_seen(institute, manager):
    client = api(manager)
    put(client, institute)
    client.post(inside(institute, "page/send/"))
    owner, address = owner_page(institute)
    version = PublicPage.objects.of(institute).get().version
    put(client, institute, about="Changed while the owner reads")
    client.post(inside(institute, "page/send/"))
    body = {"action": "publish", "version": version}
    said = owner.post(address, body, follow=True).content.decode()
    assert "was changed or decided meanwhile" in said
    assert visit(institute) is None


def test_sent_back_with_a_reason(institute, manager, django_capture_on_commit_callbacks):
    client = api(manager)
    put(client, institute)
    client.post(inside(institute, "page/send/"))
    owner, address = owner_page(institute)
    body = {"action": "send_back", "version": 1, "reason": " "}
    assert "Write the reason" in owner.post(address, body, follow=True).content.decode()
    with django_capture_on_commit_callbacks(execute=True):
        owner.post(address, {**body, "reason": "No prices, please"})
    found = client.get(inside(institute, "page/")).json()
    assert (found["state"], found["reason"]) == ("returned", "No prices, please")
    assert "No prices, please" in fake.texts(chat_of(manager))[-1]
    assert client.post(inside(institute, "page/send/")).json()["state"] == "waiting"


def test_names_need_permission_and_pictures_their_own_institute(institute, manager):
    client = api(manager)
    teachers = [{"name": "Ravi", "teaches": ""}]
    refused = put(client, institute, teachers=teachers)
    assert (refused.status_code, refused.json()) == (400, {"teachers_agreed": ["teachers_agreed"]})
    theirs = pages.add_picture(open_institute(name="Other"), "picture", photo((30, 20)))
    wrong = put(client, institute, pictures=[{"id": theirs.pk, "text": "Not ours"}])
    assert wrong.json() == {"code": "picture_gone"}
    own = upload(client, institute).json()["id"]
    assert put(client, institute, logo=own).json() == {"code": "picture_gone"}  # no logo
    assert put(client, institute, whatsapp="12").status_code == 400


def test_a_paused_institute_has_no_page(institute):
    picture = pages.add_picture(institute, "picture", photo((30, 20)))
    published(institute, pictures=[{"id": picture.pk, "text": "Us"}])
    url = f"{HOME}open/{institute.slug}/pictures/{picture.pk}/"
    assert APIClient().get(url).status_code == 200
    Institute.objects.filter(pk=institute.pk).update(status="paused")
    assert APIClient().get(url).status_code == 404
    assert APIClient().get(f"{HOME}open/{institute.slug}/").status_code == 404


def test_the_page_names_no_batch_and_no_hidden_course(institute):
    course = course_in(institute)
    course.in_form = False
    course.save()
    published(institute)
    assert course.name not in APIClient().get(f"{HOME}open/{institute.slug}/").content.decode()


def test_pictures_nobody_shows_go_after_a_day(institute):
    kept = pages.add_picture(institute, "picture", photo((30, 20)))
    forgotten = pages.add_picture(institute, "picture", photo((30, 20)))
    fresh = pages.add_picture(institute, "picture", photo((30, 20)))
    old = timezone.now() - timedelta(days=2)
    PagePicture.objects.of(institute).exclude(pk=fresh.pk).update(created_at=old)
    pages.save(institute, words(pictures=[{"id": kept.pk, "text": "Us"}]))
    left = set(PagePicture.objects.of(institute).values_list("pk", flat=True))
    assert left == {kept.pk, fresh.pk} and forgotten.pk not in left


def test_a_logo_without_background_gets_a_white_one(institute, manager):
    out = io.BytesIO()
    Image.new("RGBA", (50, 50), (0, 0, 0, 0)).save(out, "PNG")
    file = SimpleUploadedFile("logo.png", out.getvalue(), content_type="image/png")
    made = upload(api(manager), institute, "logo", file).json()["id"]
    content = bytes(PagePicture.objects.of(institute).get(pk=made).content)
    assert Image.open(io.BytesIO(content)).getpixel((25, 25)) == (255, 255, 255)


def test_the_front_desk_and_teachers_leave_the_page_alone(institute):
    desk = make("Desk")
    other = open_institute((desk, ["front_desk", "teacher"]))
    assert api(desk).get(inside(other, "page/")).status_code == 403
    assert put(api(desk), other).status_code == 403
