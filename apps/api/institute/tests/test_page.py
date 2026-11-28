"""Slice 016 research R1: the institute page owns the reserved slug `institute`, once per home."""

import pytest
from django.core.exceptions import ValidationError

from cms.models import StandardPage, reserved_slug_error
from cms.tests.factories import build_site
from institute.models import InstitutePage

pytestmark = pytest.mark.django_db


@pytest.fixture
def pages():
    return build_site()


def test_only_the_institute_page_may_use_the_reserved_slug(pages):
    home = pages["home"]
    assert reserved_slug_error("institute", home) is not None
    assert reserved_slug_error("institute", home, StandardPage()) is not None
    assert reserved_slug_error("institute", home, InstitutePage()) is None
    assert reserved_slug_error("donate", home, InstitutePage()) is not None


def test_slug_must_be_institute(pages):
    with pytest.raises(ValidationError) as caught:
        pages["home"].add_child(instance=InstitutePage(title="Shreeji", slug="shreeji"))
    assert caught.value.message_dict["slug"] == ["The institute page's slug must be “institute”."]


def test_one_institute_page_per_home(pages):
    home = pages["home"]
    assert InstitutePage.can_create_at(home)
    home.add_child(instance=InstitutePage(title="Shreeji Tutorials", slug="institute"))
    assert not InstitutePage.can_create_at(home)


def test_only_under_a_home_page(pages):
    assert not InstitutePage.can_create_at(pages["about"])
