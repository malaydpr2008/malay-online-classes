"""Slice 017 research R8/R10, FR-003, FR-003a, FR-015a: what the site setup does to production."""

from unittest import mock

import pytest
from django.core.management import call_command
from django.test import Client
from wagtail.models import Locale

from cms.models import HomePage
from institute.models import InstituteGalleryPage, InstitutePage, PartnerInstitute

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _no_revalidation():
    with mock.patch("cms.revalidate.schedule"):
        yield


def resolve(path: str, locale: str = "en") -> int:
    response = Client().get("/api/v1/cms/pages/resolve/", {"path": path, "locale": locale})
    return response.status_code


def institute(language: str = "en") -> InstitutePage:
    return InstitutePage.objects.get(locale__language_code=language)


def test_a_fresh_site_gets_a_live_institute_page_in_both_languages():
    call_command("setup_site")
    english, hindi = institute("en"), institute("hi")
    assert english.live and hindi.live
    assert english.title == "Shreeji Tutorials" and hindi.title == "श्रीजी ट्यूटोरियल्स"
    assert english.seo_title.startswith("Shreeji Tutorials, Dungarpur")
    assert [block.block_type for block in english.body][-1] == "contact_map"
    assert resolve("/institute") == 200
    page = Client().get("/api/v1/cms/pages/resolve/", {"path": "/institute", "locale": "hi"}).json()
    assert page["content_locale"] == "hi" and not page["fallback"]
    # the gallery waits for photos as a draft
    galleries = InstituteGalleryPage.objects.all()
    assert {g.locale.language_code for g in galleries} == {"en", "hi"}
    assert not any(g.live for g in galleries)
    assert resolve("/institute/gallery") == 404


def test_running_the_setup_again_changes_nothing():
    call_command("setup_site")
    revisions = institute().revisions.count()
    call_command("setup_site")
    call_command("seed_cms")
    assert institute().revisions.count() == revisions
    assert InstituteGalleryPage.objects.count() == 2


def test_016s_empty_draft_is_filled_and_published():
    """Production holds no page yet; dev databases hold 016's never-published empty draft."""
    from cms.site_setup import ensure_home

    home = ensure_home("Home", [])
    draft = InstitutePage(title="Shreeji Tutorials", slug="institute", live=False)
    home.add_child(instance=draft)
    draft.save_revision()
    call_command("setup_site")
    draft.refresh_from_db()
    assert draft.live and len(draft.body) > 0


def test_a_page_published_once_is_never_touched_again(django_user_model):
    call_command("setup_site")
    page = institute()
    editor = django_user_model.objects.create(email="editor@example.com")
    page.title = "Shreeji Tutorials, Dungarpur"
    page.body = page.body.raw_data[:2]
    page.save_revision(user=editor).publish()
    call_command("setup_site")
    page.refresh_from_db()
    assert page.title == "Shreeji Tutorials, Dungarpur" and len(page.body) == 2

    page.unpublish()
    call_command("setup_site")
    page.refresh_from_db()
    assert not page.live  # an unpublish is the owner's choice
    # slice 018d (spec edge cases): the live Hindi version stands in for English readers…
    assert resolve("/institute") == 200
    hindi = institute("hi")
    hindi.unpublish()
    call_command("setup_site")
    hindi.refresh_from_db()
    assert not hindi.live  # …until it is unpublished too
    assert resolve("/institute") == 404


def test_force_resets_the_page_to_the_default():
    call_command("setup_site")
    page = institute()
    page.body = []
    page.save_revision().publish()
    call_command("seed_cms", "--force")
    page.refresh_from_db()
    assert len(page.body) > 10 and page.live


def test_the_phone_is_filled_only_where_empty():
    call_command("setup_site")
    phones = set(PartnerInstitute.objects.values_list("phone", flat=True))
    assert phones == {"+91 94687 39118"}  # English and Hindi (synchronised)

    PartnerInstitute.objects.update(phone="+91 90000 00000")
    call_command("setup_site")
    assert set(PartnerInstitute.objects.values_list("phone", flat=True)) == {"+91 90000 00000"}


def test_a_record_made_before_017_gets_the_phone():
    english = PartnerInstitute.objects.create(
        locale=Locale.objects.get(language_code="en"), name="Shreeji Tutorials", phone=""
    )
    hindi = english.copy_for_translation(Locale.objects.get(language_code="hi"))
    hindi.save()
    call_command("setup_site")
    assert set(PartnerInstitute.objects.values_list("phone", flat=True)) == {"+91 94687 39118"}


# ── FR-003a: a home page nobody saved follows the current default ────────────────────────────


def _home_types(language: str = "en") -> list[str]:
    home = HomePage.objects.get(locale__language_code=language)
    return [block.block_type for block in home.body]


def test_a_home_only_the_setup_saved_is_upgraded():
    call_command("setup_site")
    for language in ("en", "hi"):
        home = HomePage.objects.get(locale__language_code=language)
        home.body = home.body.raw_data[:3]  # e.g. production's pre-016 composition
        home.save_revision().publish()  # no user: the setup
    call_command("setup_site")
    for language in ("en", "hi"):
        assert "instructor_spotlight" in _home_types(language)  # the Shreeji Tutorials band
    revisions = HomePage.objects.get(locale__language_code="en").revisions.count()
    call_command("setup_site")
    assert HomePage.objects.get(locale__language_code="en").revisions.count() == revisions


def test_a_home_a_person_saved_is_left_alone(django_user_model):
    call_command("setup_site")
    home = HomePage.objects.get(locale__language_code="en")
    editor = django_user_model.objects.create(email="owner@example.com")
    home.body = home.body.raw_data[:3]
    home.save_revision(user=editor).publish()
    call_command("setup_site")
    assert len(_home_types()) == 3
