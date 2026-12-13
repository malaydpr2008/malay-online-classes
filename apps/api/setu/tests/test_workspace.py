"""US1 and US4 in the staff area (contracts/workspace.md): the owner decides and sees totals."""

from __future__ import annotations

from html import unescape
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from accounts import roles
from cms.tests.factories import staff_client
from setu import papers, services
from setu.models import Institute, Person, SetuSettings

from .conftest import FORM, HOME, api, inside, make, make_staff, open_institute, photo

pytestmark = pytest.mark.django_db
LIST = "/cms-admin/setu/"


def apply(user: Any = None, paper: Any = None, **changes: str) -> Institute:
    values = {**FORM, "phone": "+919876543210", **changes}
    return services.apply(user or make_staff(), values, papers.read(paper or photo((40, 30))))


def owner() -> Any:
    return staff_client("owner@example.com", roles.SUPER_ADMIN)


def page(client: Any, url: str) -> str:
    response = client.get(url)
    assert response.status_code == 200, url
    return str(response.content.decode())


def act(client: Any, institute: Institute, action: str, **more: str) -> str:
    url = f"{LIST}{institute.pk}/"
    response = client.post(url, {"action": action, **more}, follow=True)
    assert response.status_code == 200
    institute.refresh_from_db()
    return str(response.content.decode())


@pytest.mark.parametrize("role", [roles.ADMIN, roles.CONTENT_EDITOR, roles.REVIEWER])
def test_only_the_owner_finds_it(role):
    institute = apply()
    client = staff_client("a@example.com", role)
    for url in (LIST, f"{LIST}{institute.pk}/", f"{LIST}{institute.pk}/paper/"):
        assert client.get(url).status_code in (302, 403), url
    assert client.post(f"{LIST}{institute.pk}/", {"action": "approve"}).status_code in (302, 403)
    institute.refresh_from_db()
    assert institute.status == "waiting"
    home = page(client, "/cms-admin/")
    assert LIST not in home and "Institutes that applied" not in home


def test_the_way_from_the_menu_to_approved():
    client, ravi = owner(), make_staff("Ravi Verma")
    assert "Institutes that applied" not in page(client, "/cms-admin/")
    institute = apply(ravi)
    home = page(client, "/cms-admin/")
    assert "Institutes that applied" in home and "Shreeji Tutorials (1)" in home
    listed = page(client, LIST)
    assert f'href="{LIST}{institute.pk}/"' in listed and "Ravi Verma" in listed
    shown = page(client, f"{LIST}{institute.pk}/")
    for words in ("12 Station Road, Bhopal", "+919876543210", ravi.email, "See the paper (Photo)"):
        assert words in shown
    assert "Pause it" not in shown and "new head" not in shown
    assert "is approved" in act(client, institute, "approve")
    assert institute.status == "approved"
    assert "already decided" in act(client, institute, "decline", reason="Too late")
    assert "1 (1 with the role Head)" in page(client, f"{LIST}{institute.pk}/")


def test_declining_needs_a_reason():
    client, institute = owner(), apply()
    assert "Write the reason" in act(client, institute, "decline", reason="  ")
    assert institute.status == "waiting"
    act(client, institute, "decline", reason="The photo is dark.")
    assert (institute.status, institute.reason) == ("declined", "The photo is dark.")


def test_pausing_and_opening_again():
    client, head = owner(), make()
    institute = open_institute((head, ["head"]))
    act(client, institute, "pause", reason="Please call us")
    assert api(head).get(inside(institute)).json()["reason"] == "Please call us"
    assert api(head).patch(inside(institute), {"city": "Goa"}, format="json").status_code == 409
    act(client, institute, "resume")
    assert (institute.status, institute.reason) == ("approved", "")
    assert api(head).patch(inside(institute), {"city": "Goa"}, format="json").status_code == 200


def test_the_owner_marks_shreeji_tutorials_own_centre():
    client = owner()
    first = open_institute((make(), ["head"]), name="Asha Classes")
    second = open_institute((make("Asha"), ["head"]), name="Ravi Coaching")
    assert "Make it Shreeji Tutorials' own centre" in unescape(page(client, f"{LIST}{first.pk}/"))
    assert "Asha Classes is Shreeji Tutorials' own centre." in unescape(
        act(client, first, "centre_set")
    )
    shown = unescape(act(client, second, "centre_set"))
    first.refresh_from_db()
    assert (first.brand_centre, second.brand_centre) == (False, True)
    assert "It is not our own centre" in shown and "Marked as Shreeji Tutorials" in shown
    act(client, second, "centre_clear")
    assert not Institute.objects.filter(brand_centre=True).exists()


def test_a_link_for_a_new_head_when_the_old_one_is_gone():
    client, head = owner(), make()
    institute = open_institute((head, ["head"]))
    assert "Institutes without a head" not in page(client, "/cms-admin/")
    head.delete()
    assert "Institutes without a head" in page(client, "/cms-admin/")
    assert "no head" in page(client, LIST)
    shown = act(client, institute, "head_link")
    token = shown.partition("/institute/invite/")[2].partition('"')[0]
    assert token and token not in page(client, f"{LIST}{institute.pk}/")  # that one time only
    new = make("Asha")
    assert api(new).post(f"{HOME}invites/{token}/").json() == {"slug": institute.slug}
    assert Person.objects.of(institute).get().roles == ["head"]


def test_the_owner_changes_the_name_and_the_address_stays():
    client, institute = owner(), open_institute((make(), ["head"]))
    slug = institute.slug
    act(client, institute, "rename", name="Ravi Academy")
    assert (institute.name, institute.slug) == ("Ravi Academy", slug)


def test_the_owner_sees_totals_and_no_people():
    """FR-016: the institute's people and what they did among themselves aren't on the pages."""
    client = owner()
    head, teacher = make("Ravi Verma"), make("Meena Shah")
    institute = open_institute((head, ["head"]), (teacher, ["teacher"]))
    services.invite(institute, head, "Somebody", ["teacher"])
    both = page(client, LIST) + page(client, f"{LIST}{institute.pk}/")
    assert "2 (1 with the role Head)" in both
    for words in ("Meena", teacher.email, "Ravi Verma", head.email, "Invitation made"):
        assert words not in both


def test_the_paper_opens_for_the_owner_only():
    client = owner()
    shown = client.get(f"{LIST}{apply().pk}/paper/")
    assert shown["Content-Type"] == "image/jpeg" and shown.content[:2] == b"\xff\xd8"
    assert "no-store" in shown["Cache-Control"]
    pdf = SimpleUploadedFile("paper.pdf", b"%PDF-1.7 registration")
    shown = client.get(f"{LIST}{apply(paper=pdf).pk}/paper/")
    assert shown["Content-Disposition"].startswith("attachment")
    assert shown["X-Content-Type-Options"] == "nosniff"
    assert client.get(f"{LIST}{open_institute().pk}/paper/").status_code == 404


def test_the_switch():
    client, member = owner(), make()
    assert api(member).get(HOME).json()["may_apply"] is False
    client.post(LIST, {"action": "who", "who": "members"})
    assert api(member).get(HOME).json()["may_apply"] is True
    client.post(LIST, {"action": "who", "who": "staff"})
    assert SetuSettings.load().open_to_members is False
