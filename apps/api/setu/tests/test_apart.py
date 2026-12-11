"""SC-003: every address of the service, tried by people who have no business there.

The list is read from `setu/urls.py`, so a new address is tried without anybody thinking of it. One
whose view isn't an `InstituteView` fails `test_every_inside_address_has_the_guard`.
"""

from __future__ import annotations

from typing import Any

import pytest
from django.urls import URLPattern
from rest_framework.test import APIClient

from setu import services, urls
from setu.api import InstituteView
from setu.models import Institute, Person

from .conftest import HOME, api, inside, make, open_institute, place

pytestmark = pytest.mark.django_db
PREFIX = "institutes/<slug:slug>/"
METHODS = ["get", "post", "put", "patch", "delete"]
INSIDE = [p for p in urls.urlpatterns if str(p.pattern).startswith("institutes/")]


def view_of(pattern: URLPattern) -> Any:
    return pattern.callback.view_class  # type: ignore[attr-defined]


def world() -> dict[str, Any]:
    """Two institutes, each with a head, a teacher and an open invitation."""
    found: dict[str, Any] = {}
    for key in ("ours", "theirs"):
        head, teacher = make(f"{key} head"), make(f"{key} teacher")
        institute = open_institute((head, ["head"]), (teacher, ["teacher"]), name=f"{key} School")
        row, _ = services.invite(institute, head, "Somebody", ["teacher"])
        found[key] = {"institute": institute, "head": head, "teacher": teacher, "invite": row}
    return found


def address(pattern: URLPattern, institute: Institute, target: dict[str, Any]) -> str:
    """The address in `institute`, with the number of `target`'s teacher or invitation in it."""
    rest = str(pattern.pattern).removeprefix(PREFIX)
    person = place(target["institute"], target["teacher"])
    number = person.pk if rest.startswith("people") else target["invite"].pk
    return inside(institute, rest.replace("<int:pk>", str(number)))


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
        url = (
            address(pattern, there["institute"], there)
            if pattern in INSIDE
            else HOME + rest.replace("<slug:slug>", "x").replace("<str:token>", "x")
        )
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
