"""Hindi to update (slice 018c US3, FR-009..FR-013, FR-017, SC-003, SC-004).

"By a person" means `revision.publish(user=…)`, which Wagtail logs as `wagtail.publish` with
that user.
The YouTube sync's own run is tested in `ytsync/tests/test_hindi_to_update.py`.
"""

from __future__ import annotations

from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from wagtail.models import Locale, PageLogEntry

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from cms.models import SavedBlock, StandardPage
from cms.tests.factories import build_site, rich_text, staff_client
from workspace import attention, hindi
from workspace.models import UPDATE_HINDI

pytestmark = pytest.mark.django_db

LIST = "/cms-admin/reports/hindi/"


def person(role: str, email: str) -> Any:
    return make_user(email, role=role)[0]


@pytest.fixture
def admin() -> Any:
    return person(roles.ADMIN, "hindi-admin@example.com")


@pytest.fixture
def pair(admin: Any) -> tuple[StandardPage, StandardPage]:
    """An English page and its Hindi version, the Hindi published after the English."""
    site = build_site()
    english = StandardPage(title="Fees", slug="fees", body=[rich_text("<p>₹500</p>")])
    site["home"].add_child(instance=english)
    english.save_revision(user=admin).publish(user=admin)
    translation = english.copy_for_translation(Locale.objects.get(language_code="hi"))
    hindi_page = translation.specific
    hindi_page.title = "फ़ीस"
    hindi_page.save_revision(user=admin).publish(user=admin)
    return StandardPage.objects.get(pk=english.pk), StandardPage.objects.get(pk=hindi_page.pk)


def republish(page: Any, user: Any = None, *, log_action: bool = True) -> None:
    page = type(page).objects.get(pk=page.pk)
    page.save_revision(user=user).publish(user=user, log_action=log_action)


def waiting_ids(user: Any) -> list[int]:
    return [item.hindi.pk for item in hindi.waiting(user)]


def test_nothing_waits_when_hindi_is_newer(pair: Any, admin: Any) -> None:
    assert hindi.count(admin) == 0


def test_a_person_publishing_english_lists_the_hindi(pair: Any, admin: Any) -> None:
    english, hindi_page = pair
    republish(english, admin)
    assert hindi.count(admin) == 1
    [item] = hindi.waiting(admin)
    assert item.hindi.pk == hindi_page.pk and item.english_id == english.pk
    assert item.edit_url == f"/cms-admin/pages/{hindi_page.pk}/edit/"
    assert item.english_url == f"/cms-admin/pages/{english.pk}/edit/"
    assert item.english_by  # who published the English


def test_publishing_the_hindi_clears_it(pair: Any, admin: Any) -> None:
    english, hindi_page = pair
    republish(english, admin)
    republish(hindi_page, admin)
    assert hindi.count(admin) == 0


def test_a_hindi_draft_does_not_clear_it(pair: Any, admin: Any) -> None:
    english, hindi_page = pair
    republish(english, admin)
    StandardPage.objects.get(pk=hindi_page.pk).save_revision(user=admin)
    assert hindi.count(admin) == 1


def test_up_to_date_clears_it_until_english_changes_again(pair: Any, admin: Any) -> None:
    english, hindi_page = pair
    republish(english, admin)
    hindi.mark(admin, hindi.PAGE, hindi_page.pk)
    assert hindi.count(admin) == 0
    entry = PageLogEntry.objects.get(page=hindi_page, action=hindi.MARK_ACTION)
    assert entry.user == admin
    assert entry.message == hindi.MARK_LABEL  # shows in the page's history
    republish(english, admin)
    assert hindi.count(admin) == 1


def test_automatic_publishes_do_not_count(pair: Any, admin: Any) -> None:
    english, _ = pair
    republish(english, None)  # a job: no person
    republish(english, admin, log_action=False)  # as the YouTube sync does
    assert hindi.count(admin) == 0


def test_pages_without_a_hindi_version_never_count(admin: Any) -> None:
    site = build_site()
    alone = StandardPage(title="English only", slug="english-only")
    site["home"].add_child(instance=alone)
    alone.save_revision(user=admin).publish(user=admin)
    republish(alone, admin)
    assert hindi.count(admin) == 0


def test_an_unpublished_or_deleted_english_drops_out(pair: Any, admin: Any) -> None:
    english, hindi_page = pair
    republish(english, admin)
    StandardPage.objects.get(pk=english.pk).unpublish(user=admin)
    assert hindi.count(admin) == 0
    republish(english, admin)
    assert hindi.count(admin) == 1
    StandardPage.objects.get(pk=hindi_page.pk).delete()
    assert hindi.count(admin) == 0


def test_a_never_published_hindi_is_listed(admin: Any) -> None:
    site = build_site()
    english = StandardPage(title="New", slug="new")
    site["home"].add_child(instance=english)
    english.save_revision(user=admin).publish(user=admin)
    english.copy_for_translation(Locale.objects.get(language_code="hi"))
    republish(english, admin)
    assert hindi.count(admin) == 1
    [item] = hindi.waiting(admin)
    assert item.hindi_updated_at is None


def test_saved_blocks_are_listed(admin: Any) -> None:
    content = [{"type": "divider", "value": {"style": "dots"}}]
    english = SavedBlock.objects.create(name="Promo", content=content, live=False)
    english.save_revision(user=admin).publish(user=admin)
    translation = english.copy_for_translation(Locale.objects.get(language_code="hi"))
    translation.save()
    translation.save_revision(user=admin).publish(user=admin)
    assert hindi.count(admin) == 0
    english = SavedBlock.objects.get(pk=english.pk)
    english.save_revision(user=admin).publish(user=admin)
    [item] = hindi.waiting(admin)
    assert item.kind == hindi.SAVED_BLOCK and item.type_label == "Saved block"
    assert f"/{translation.pk}/" in item.edit_url
    hindi.mark(admin, hindi.SAVED_BLOCK, translation.pk)
    assert hindi.count(admin) == 0


def test_roles(pair: Any, admin: Any) -> None:
    english, _ = pair
    republish(english, admin)
    assert (
        Permission.objects.get(codename="update_hindi")
        in Group.objects.get(name=roles.CONTENT_EDITOR).permissions.all()
    )
    editor = person(roles.CONTENT_EDITOR, "hindi-editor@example.com")
    assert editor.has_perm(UPDATE_HINDI) and hindi.count(editor) == 1
    for role in (roles.REVIEWER, roles.WRITER):
        user = person(role, f"hindi-{role.replace(' ', '').lower()}@example.com")
        assert not user.has_perm(UPDATE_HINDI), role


def test_the_dashboard_and_the_list(pair: Any) -> None:
    english, hindi_page = pair
    client = staff_client("hindi-list@example.com", roles.ADMIN)
    republish(english, get_user_model().objects.get(email="hindi-list@example.com"))
    dashboard = client.get("/cms-admin/").content.decode()
    assert "Hindi to update" in dashboard
    html = client.get(LIST).content.decode()
    assert "फ़ीस" in html and "Up to date" in html
    response = client.post(f"{LIST}page/{hindi_page.pk}/up-to-date/")
    assert response.status_code == 302
    assert "Every Hindi page is up to date" in client.get(LIST).content.decode()
    assert client.get(f"{LIST}page/{hindi_page.pk}/up-to-date/").status_code == 405


def test_others_are_refused(pair: Any) -> None:
    _, hindi_page = pair
    for role in (roles.REVIEWER, roles.WRITER):
        email = f"refused-{role.replace(' ', '').lower()}@example.com"
        client = staff_client(email, role)
        request = client.get("/cms-admin/").wsgi_request
        assert "hindi" not in attention.counts(request)
        assert client.get(LIST).status_code in (302, 403)
        assert client.post(f"{LIST}page/{hindi_page.pk}/up-to-date/").status_code in (302, 403)
    assert not PageLogEntry.objects.filter(action=hindi.MARK_ACTION).exists()


def test_marking_an_item_not_on_the_list_is_404(pair: Any) -> None:
    _, hindi_page = pair
    client = staff_client("hindi-404@example.com", roles.ADMIN)
    assert client.post(f"{LIST}page/{hindi_page.pk}/up-to-date/").status_code == 404
    assert client.post(f"{LIST}other/{hindi_page.pk}/up-to-date/").status_code == 404


def test_queries_do_not_grow_with_the_list(admin: Any, django_assert_max_num_queries: Any) -> None:
    site = build_site()
    hi = Locale.objects.get(language_code="hi")
    for number in range(30):
        english = StandardPage(title=f"Page {number}", slug=f"page-{number}")
        site["home"].add_child(instance=english)
        english.save_revision(user=admin).publish(user=admin)
        english.copy_for_translation(hi)
        republish(english, admin)
    admin = type(admin).objects.get(pk=admin.pk)  # fresh permission cache
    with django_assert_max_num_queries(8):
        assert hindi.count(admin) == 30
