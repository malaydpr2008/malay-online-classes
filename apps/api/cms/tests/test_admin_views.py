"""US2: admins edit and publish the home page; actions are logged (FR-005); Editors submit."""

import pytest
from wagtail.models import PageLogEntry

from accounts import roles
from accounts.models import User

from .factories import build_site, hero, staff_client

pytestmark = pytest.mark.django_db


def test_admin_can_edit_and_publish_the_home_page():
    home = build_site()["home"]
    client = staff_client("admin@x.com", roles.ADMIN)
    html = client.get(f"/cms-admin/pages/{home.pk}/edit/").content.decode()
    assert 'name="action-publish"' in html


def test_editor_can_only_submit_for_review():
    home = build_site()["home"]
    client = staff_client("editor@x.com", roles.CONTENT_EDITOR)
    response = client.get(f"/cms-admin/pages/{home.pk}/edit/")
    assert response.status_code == 200
    html = response.content.decode()
    assert 'name="action-submit"' in html
    assert 'name="action-publish"' not in html


def test_publish_is_logged_with_the_user_and_visible_to_admins():
    home = build_site()["home"]
    client = staff_client("admin@x.com", roles.ADMIN)
    admin = User.objects.get(email="admin@x.com")
    home.body = [hero("Edited")]
    home.save_revision(user=admin).publish(user=admin)
    entry = PageLogEntry.objects.filter(page=home, action="wagtail.publish").latest("timestamp")
    assert entry.user == admin
    history = client.get(f"/cms-admin/pages/{home.pk}/history/")
    assert history.status_code == 200
    assert "admin@x.com" in history.content.decode() or "Admin Tester" in history.content.decode()
    assert client.get("/cms-admin/reports/site-history/").status_code == 200
