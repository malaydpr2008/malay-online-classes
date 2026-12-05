"""Roles → article rights (T024, FR-018 to FR-021): Writers write their own, Reviewers publish."""

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from blog.models import ArticlePage
from blog.tests.factories import article, blog_index
from cms.tests.factories import staff_client

pytestmark = pytest.mark.django_db


def user(role, email=None):
    return make_user(email or f"{role.replace(' ', '').lower()}@x.com", role=role)[0]


def test_writer_writes_only_their_own_articles(pages):
    writer = user(roles.WRITER)
    other = user(roles.WRITER, "other-writer@x.com")
    own = article("Mine", "mine-one", publish=False, owner=writer)
    theirs = article("Theirs", "theirs-one", publish=False, owner=other)
    for language in ("en", "hi"):
        assert blog_index(language).permissions_for_user(writer).can_add_subpage()
    assert own.permissions_for_user(writer).can_edit()
    assert not own.permissions_for_user(writer).can_publish()
    assert not theirs.permissions_for_user(writer).can_edit()


def test_writer_has_no_rights_outside_the_blog(pages):
    writer = user(roles.WRITER)
    assert not pages["home"].permissions_for_user(writer).can_add_subpage()
    assert not pages["home"].permissions_for_user(writer).can_edit()
    for perm in (
        "courses.change_subject",
        "courses.add_tag",
        "blog.feature_article",
        "blog.add_blogcategory",
    ):
        assert not writer.has_perm(perm)
    assert writer.has_perm("wagtailadmin.access_admin") and writer.has_perm(
        "blog.view_blogcategory"
    )


def test_editor_edits_any_article_and_reviewer_publishes(pages):
    page = article("Any", "any-one", publish=False, owner=user(roles.WRITER))
    editor, reviewer = user(roles.CONTENT_EDITOR), user(roles.REVIEWER)
    assert page.permissions_for_user(editor).can_edit()
    assert not page.permissions_for_user(editor).can_publish()
    assert page.permissions_for_user(reviewer).can_publish()
    assert editor.has_perm("blog.feature_article") and reviewer.has_perm("blog.feature_article")


def test_writer_admin_pages(pages):
    client = staff_client("writer@x.com", roles.WRITER)
    writer = get_user_model().objects.get(email="writer@x.com")
    own = article("Mine", "mine-one", publish=False, owner=writer)
    theirs = article("Theirs", "theirs-one", publish=False, owner=user(roles.WRITER, "o@x.com"))
    response = client.get(f"/cms-admin/pages/{own.pk}/edit/")
    assert response.status_code == 200
    assert 'name="featured"' not in response.content.decode()  # featuring needs feature_article
    assert client.get(f"/cms-admin/pages/{theirs.pk}/edit/").status_code in (302, 403)
    assert client.get(f"/cms-admin/pages/{pages['home'].pk}/edit/").status_code in (302, 403)
    assert client.get("/cms-admin/users/").status_code in (302, 403, 404)  # users live in /admin/
    admin = client.get("/admin/")  # staff pass the 2FA policy; Django shows only what they may edit
    assert "/admin/accounts/user/" not in admin.content.decode()


def test_writer_is_offered_submit_not_publish(pages):
    client = staff_client("writer@x.com", roles.WRITER)
    writer = get_user_model().objects.get(email="writer@x.com")
    own = article("Mine", "mine-one", publish=False, owner=writer)
    html = client.get(f"/cms-admin/pages/{own.pk}/edit/").content.decode()
    assert 'name="action-publish"' not in html
    assert 'name="action-submit"' in html
    assert not ArticlePage.objects.get(pk=own.pk).live


def test_writer_without_two_factor_is_kept_out(pages):
    client = Client()
    client.force_login(make_user("plain-writer@x.com", role=roles.WRITER)[0])
    assert client.get("/cms-admin/").status_code in (302, 403)


def test_new_article_menu_leads_to_the_add_form(pages):
    client = staff_client("writer@x.com", roles.WRITER)
    for language in ("en", "hi"):
        response = client.get(f"/cms-admin/blog/new/{language}/")
        assert response.status_code == 302
        assert response["Location"].endswith(
            f"/pages/add/blog/articlepage/{blog_index(language).pk}/"
        )
    assert "New article (English)" in client.get("/cms-admin/").content.decode()
    reader = staff_client("instructor@x.com", roles.INSTRUCTOR)
    assert reader.get("/cms-admin/blog/new/en/").status_code in (302, 403)


def test_start_from_shows_on_create_only(pages):
    client = staff_client("writer@x.com", roles.WRITER)
    add = client.get(
        f"/cms-admin/pages/add/blog/articlepage/{blog_index('en').pk}/"
    ).content.decode()
    assert 'name="start_from"' in add
    writer = get_user_model().objects.get(email="writer@x.com")
    own = article("Mine", "mine-one", publish=False, owner=writer)
    assert (
        'name="start_from"' not in client.get(f"/cms-admin/pages/{own.pk}/edit/").content.decode()
    )
