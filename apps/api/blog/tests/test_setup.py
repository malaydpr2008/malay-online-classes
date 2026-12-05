"""The blog pages start as drafts and setup never touches them again (FR-038, research R13)."""

import pytest
from django.contrib.auth.models import Group
from wagtail.models import GroupPagePermission

from blog.content import ensure_blog_pages
from blog.models import BlogIndexPage
from cms.tests.factories import build_site

pytestmark = pytest.mark.django_db


def test_creates_two_drafts_once(db):
    build_site()
    ensure_blog_pages()
    ensure_blog_pages()
    pages = BlogIndexPage.objects.all()
    assert sorted(p.locale.language_code for p in pages) == ["en", "hi"]
    assert not any(p.live for p in pages)
    assert {p.url_path.rsplit("/", 2)[-2] for p in pages} == {"blog"}
    hindi = BlogIndexPage.objects.get(locale__language_code="hi")
    assert hindi.title == "ब्लॉग"  # on the row, not only in the draft revision
    hindi.save_revision().publish()
    hindi.refresh_from_db()
    assert hindi.title == "ब्लॉग"


def test_published_blog_is_left_alone(db):
    build_site()
    blog = ensure_blog_pages()
    blog.title = "Our blog"
    blog.save_revision().publish()
    ensure_blog_pages()
    blog.refresh_from_db()
    assert blog.live and blog.title == "Our blog"
    blog.unpublish()
    ensure_blog_pages()
    blog.refresh_from_db()
    assert not blog.live


def test_writer_can_add_under_both_blogs(db):
    build_site()
    ensure_blog_pages()
    writer = Group.objects.get(name="Writer")
    for page in BlogIndexPage.objects.all():
        codenames = set(
            GroupPagePermission.objects.filter(group=writer, page=page).values_list(
                "permission__codename", flat=True
            )
        )
        assert codenames == {"add_page"}


def test_seed_cms_creates_the_drafts_and_menu_links(db):
    from django.core.management import call_command

    from cms.models import NavigationMenu

    call_command("seed_cms")
    call_command("seed_cms")  # idempotent
    blog = BlogIndexPage.objects.get(locale__language_code="en")
    assert not blog.live
    for menu in NavigationMenu.objects.all():
        pages = [item.value.get("page") for item in menu.items]
        assert sum(1 for page in pages if page and page.pk == blog.pk) == 1
