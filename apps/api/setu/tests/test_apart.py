"""SC-003: every address of the service, tried by people who have no business there.

The list is read from `setu/urls.py`, so a new address is tried without anybody thinking of it. One
whose view isn't an `InstituteView` fails `test_every_inside_address_has_the_guard`.
"""

from __future__ import annotations

from typing import Any

import pytest
from django.core.cache import cache
from django.urls import URLPattern
from rest_framework.test import APIClient

from setu import documents, services, urls
from setu.api import InstituteView
from setu.api_members import CentreView, OpenInstituteView
from setu.api_pages import OpenPictureView
from setu.models import Institute, Person

from .conftest import HOME, api, inside, make, open_institute, place, student_in

pytestmark = pytest.mark.django_db
PREFIX = "institutes/<slug:slug>/"
METHODS = ["get", "post", "put", "patch", "delete"]
INSIDE = [p for p in urls.urlpatterns if str(p.pattern).startswith("institutes/")]


def view_of(pattern: URLPattern) -> Any:
    return pattern.callback.view_class  # type: ignore[attr-defined]


def world() -> dict[str, Any]:
    """Two institutes, each with people, an open invitation, a student and a registration."""
    found: dict[str, Any] = {}
    for key in ("ours", "theirs"):
        head, teacher = make(f"{key} head"), make(f"{key} teacher")
        institute = open_institute((head, ["head"]), (teacher, ["teacher"]), name=f"{key} School")
        row, _ = services.invite(institute, head, "Somebody", ["teacher"])
        found[key] = {"institute": institute, "head": head, "teacher": teacher, "invite": row}
        found[key].update(student_in(institute))
        found[key]["document"] = a_receipt(institute, head)
    return found


def a_receipt(institute: Institute, head: Any) -> Any:
    kinds = {"signer_name": "Head", "signer_title": "", "receipt_note": "", "kinds": ["receipt"]}
    documents.save_settings(institute, head, kinds)
    return documents.make_receipt(
        institute, head, received_from="A", purpose="B", rupees=1, way="cash", language="en"
    )


def address(pattern: URLPattern, institute: Institute, target: dict[str, Any]) -> str:
    """The address in `institute`, with the numbers of `target`'s rows in it."""
    rest = str(pattern.pattern).removeprefix(PREFIX)
    row = {
        "people": place(target["institute"], target["teacher"]),
        "invites": target["invite"],
        "courses": target["course"],
        "batches": target["batch"],
        "registrations": target["registration"],
        "students": target["student"],
        "page": target["page_picture"],
        "documents": target["document"],
    }.get(rest.partition("/")[0])
    rest = rest.replace("<int:pk>", str(row.pk if row else 0))
    rest = rest.replace("<int:access>", str(target["access"].pk))
    rest = rest.replace("<str:day>", documents.today().isoformat())
    return inside(institute, rest.replace("<int:paper>", str(target["photo"].pk)))


def test_every_inside_address_has_the_guard():
    assert len(INSIDE) >= 6
    for pattern in urls.urlpatterns:
        guarded = issubclass(view_of(pattern), InstituteView)
        assert guarded == str(pattern.pattern).startswith(PREFIX), pattern


def answers(client: APIClient, url: str) -> dict[str, int]:
    return {
        method: getattr(client, method)(url, {}, format="json").status_code for method in METHODS
    }


def test_people_of_another_institute_find_nothing():
    there = world()
    ours, theirs = there["ours"], there["theirs"]
    for who in (ours["head"], ours["teacher"], make("Somebody else")):
        for pattern in INSIDE:
            cache.clear()  # more writes than a person may make in a minute
            url = address(pattern, theirs["institute"], theirs)
            assert answers(api(who), url) == dict.fromkeys(METHODS, 404), url
    assert Person.objects.of(theirs["institute"]).count() == 2


def test_it_answers_like_an_institute_that_does_not_exist():
    there = world()
    client = api(there["ours"]["head"])
    real = client.get(inside(there["theirs"]["institute"]))
    none = client.get(f"{HOME}institutes/nowhere/")
    assert (real.status_code, real.json()) == (none.status_code, none.json())


def test_a_number_of_another_institute_is_not_found_in_ones_own():
    there = world()
    ours, theirs = there["ours"], there["theirs"]
    client = api(ours["head"])
    tried = 0
    for pattern in INSIDE:
        if "<int:pk>" not in str(pattern.pattern):
            continue
        url = address(pattern, ours["institute"], theirs)
        supported = [m for m in METHODS if hasattr(view_of(pattern), m)]
        for method in supported:
            body = {"roles": ["teacher"]}
            response = getattr(client, method)(url, body, format="json")
            assert response.status_code == 404, (method, url)
            tried += 1
    assert tried >= 3
    assert Person.objects.of(theirs["institute"]).count() == 2


def test_visitors_are_asked_to_sign_in():
    there = world()["ours"]
    for pattern in urls.urlpatterns:
        rest = str(pattern.pattern)
        if view_of(pattern) in (OpenInstituteView, OpenPictureView, CentreView):
            continue  # anybody may read these (test_registering, test_pages, test_centre)
        for part, value in [
            ("<slug:slug>", "x"),
            ("<str:token>", "x"),
            ("<int:pk>", "1"),
            ("<int:doc>", "1"),
        ]:
            rest = rest.replace(part, value).replace("<str:code>", "x")
        inside_it = pattern in INSIDE
        url = address(pattern, there["institute"], there) if inside_it else HOME + rest
        assert set(answers(APIClient(), url).values()) <= {401, 403}, url


def test_a_paused_institute_is_only_read():
    there = world()["ours"]
    institute = there["institute"]
    Institute.objects.filter(pk=institute.pk).update(status="paused", reason="Please call us")
    client = api(there["head"])
    seen = client.get(inside(institute)).json()
    assert (seen["status"], seen["reason"], seen["gate"]) == ("paused", "Please call us", "open")
    for pattern in INSIDE:
        url, view = address(pattern, institute, there), view_of(pattern)
        for method in METHODS:
            if not hasattr(view, method):
                continue
            response = getattr(client, method)(url, {"roles": ["head"]}, format="json")
            if method == "get":
                assert response.status_code == 200, url
            else:
                assert (response.status_code, response.json()) == (409, {"code": "paused"}), url
    # leaving is still possible
    own = place(institute, there["teacher"])
    assert api(there["teacher"]).delete(inside(institute, f"people/{own.pk}/")).status_code == 204


def test_nothing_is_kept_by_a_cache():
    there = world()["ours"]
    for url in (HOME, inside(there["institute"]), inside(there["institute"], "people/")):
        assert api(there["head"]).get(url)["Cache-Control"] == "private, no-store"
