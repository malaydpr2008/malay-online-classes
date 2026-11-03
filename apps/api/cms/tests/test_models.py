"""Page types, slug guard (FR-013), announcements window (FR-015)."""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from wagtail.models import Locale

from cms.models import Announcement, HomePage, StandardPage, reserved_slug_error

from .factories import build_site

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "slug", ["courses", "me", "auth", "cms-admin", "dev", "api", "hi", "Courses"]
)
def test_top_level_reserved_slugs_are_refused(slug):
    site = build_site()
    assert reserved_slug_error(slug, site["home"]) is not None
    page = StandardPage(title="X", slug=slug)
    site["home"].add_child(instance=page)
    with pytest.raises(ValidationError):
        page.full_clean()


def test_reserved_words_are_fine_deeper_in_the_tree():
    site = build_site()
    assert reserved_slug_error("courses", site["about"]) is None
    assert reserved_slug_error("about-us", site["home"]) is None


def test_one_home_page_per_language():
    site = build_site()
    duplicate = HomePage(
        title="Second", slug="home2", locale=Locale.objects.get(language_code="en")
    )
    with pytest.raises(ValidationError):  # Wagtail validates on save
        site["home"].get_parent().add_child(instance=duplicate)


def test_announcement_window_and_dismiss_key_changes_on_edit():
    now = timezone.now()
    item = Announcement.objects.create(
        message="Admissions open",
        starts_at=now - timedelta(hours=1),
        ends_at=now + timedelta(hours=1),
        locale=Locale.objects.get(language_code="en"),
    )  # fmt: skip
    assert item.is_active()
    assert not item.is_active(now + timedelta(hours=2))
    key = item.dismiss_key
    item.updated_at = now + timedelta(minutes=5)
    Announcement.objects.filter(pk=item.pk).update(updated_at=item.updated_at)
    assert item.dismiss_key != key


def test_announcement_end_after_start():
    now = timezone.now()
    item = Announcement(
        message="x", starts_at=now, ends_at=now, locale=Locale.objects.get(language_code="en")
    )
    with pytest.raises(ValidationError):
        item.full_clean()
