"""FR-017: the data export, and what stays when an account is deleted."""

import pytest

from accounts.privacy import export_payload
from setu import papers, services
from setu.models import Institute, Person

from .conftest import FORM, make, make_staff, open_institute, photo

pytestmark = pytest.mark.django_db


def test_the_export_has_places_and_applications():
    ravi = make_staff()
    open_institute((ravi, ["front_desk"]), name="City School")
    values = {**FORM, "phone": "+919876543210"}
    services.apply(ravi, values, papers.read(photo((40, 30))))
    found = export_payload(ravi)["institutes"]
    assert [(row["institute"], row["roles"]) for row in found["places"]] == [
        ("City School", ["front_desk"])
    ]
    application = found["applications"][0]
    assert {key: application[key] for key in FORM} == values
    assert application["status"] == "waiting"
    nothing: dict[str, list[str]] = {
        "places": [],
        "applications": [],
        "registrations": [],
        "students": [],
    }
    assert export_payload(make())["institutes"] == nothing


def test_deleting_an_account_leaves_every_institute():
    head, teacher = make(), make("Meena Shah")
    institute = open_institute((head, ["head"]), (teacher, ["teacher"]))
    services.invite(institute, head, "Somebody", ["teacher"])
    teacher.delete()
    head.delete()
    assert Institute.objects.filter(pk=institute.pk).exists()
    assert not Person.objects.of(institute).exists()
