"""One set of names under /institute (slice 026c US4, FR-011, FR-014): reserved words, institute
addresses and pages under the Shreeji Tutorials page never take one name twice."""

from __future__ import annotations

from unittest import mock

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from cms.models import reserved_slug_error
from cms.tests.factories import build_site
from institute.models import InstituteGalleryPage, InstitutePage
from setu import services
from setu.models import Institute

from .conftest import make, open_institute

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _no_revalidation():
    with mock.patch("cms.revalidate.schedule"):
        yield


def brand_page() -> tuple[object, InstitutePage]:
    home = build_site()["home"]
    page = InstitutePage(title="Shreeji Tutorials", slug="institute")
    home.add_child(instance=page)
    return home, page


def test_a_new_institute_never_gets_a_reserved_word() -> None:
    assert services._address_for("Work") == "work-2"
    assert services._address_for("Gallery") == "gallery-2"
    assert services._address_for("Register") == "register-2"
    assert services._address_for("Apply") == "apply-2"  # an old /setu/ word too


def test_a_new_institute_never_gets_the_name_of_a_page_under_institute() -> None:
    _, brand = brand_page()
    brand.add_child(instance=InstituteGalleryPage(title="Photos", slug="photos"))
    assert services._address_for("Photos") == "photos-2"


def test_pages_under_the_brand_page_keep_off_the_services_names() -> None:
    _, brand = brand_page()
    taken = open_institute((make(), ["head"]), name="Ravi Coaching")
    gallery = InstituteGalleryPage(title="Gallery", slug="gallery")
    assert reserved_slug_error("gallery", brand, gallery) is None  # the gallery's own word
    assert reserved_slug_error("work", brand, gallery) is not None
    assert reserved_slug_error(taken.slug, brand, gallery) is not None
    assert reserved_slug_error("photos", brand, gallery) is None


def test_the_old_top_level_words_stay_refused() -> None:
    home, _ = brand_page()
    for slug in ("setu", "vidya-setu", "institutes"):
        assert reserved_slug_error(slug, home) is not None, slug


def test_the_check_reports_each_kind() -> None:
    _, brand = brand_page()
    call_command("setu_check_names")  # clean: no error
    brand.add_child(instance=InstituteGalleryPage(title="Photos", slug="photos"))
    Institute.objects.filter(pk=open_institute(name="A").pk).update(slug="work")
    Institute.objects.filter(pk=open_institute(name="B").pk).update(slug="photos")
    with pytest.raises(CommandError) as failed:
        call_command("setu_check_names")
    said = str(failed.value)
    assert "reserved: the institute address “work”" in said
    assert "institute: the institute address “photos”" in said
