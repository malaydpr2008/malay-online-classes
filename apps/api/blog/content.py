"""The blog pages for every site (research R13): `/blog` in each language, created as **drafts**.

The Owner publishes them in `/cms-admin/`; setup never publishes, unpublishes or edits them later.
Page permissions on the blog subtree are (re)asserted here because the pages don't exist when the
migrations run (data-model.md § Groups).
"""

from __future__ import annotations

from django.contrib.auth.models import Group, Permission
from django.db import transaction
from wagtail.models import GroupPagePermission, Locale, Page

from accounts.roles import CONTENT_EDITOR, REVIEWER, WRITER
from cms.models import HomePage
from cms.paths import DEFAULT_LANGUAGE

from .models import BLOG_SLUG, BlogIndexPage

TITLES = {"en": "Blog", "hi": "ब्लॉग"}

# On the blog pages. Content Editors and Reviewers already hold these on the root page (cms.0002);
# listing them keeps the blog working if the root grants change.
PAGE_PERMISSIONS = {
    WRITER: ["add_page"],  # create articles, edit their own; never publish
    CONTENT_EDITOR: ["add_page", "change_page"],
    REVIEWER: ["change_page", "publish_page"],
}


def _grant(page: Page) -> None:
    for name, codenames in PAGE_PERMISSIONS.items():
        group = Group.objects.filter(name=name).first()
        if group is None:
            continue
        for codename in codenames:
            permission = Permission.objects.get(
                content_type__app_label="wagtailcore", codename=codename
            )
            GroupPagePermission.objects.get_or_create(group=group, page=page, permission=permission)


@transaction.atomic
def ensure_blog_pages() -> BlogIndexPage:
    """The English blog under the English home and its translations, as drafts when missing."""
    blog = BlogIndexPage.objects.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    if blog is None:
        home = HomePage.objects.get(locale__language_code=DEFAULT_LANGUAGE)
        blog = BlogIndexPage(title=TITLES[DEFAULT_LANGUAGE], slug=BLOG_SLUG, live=False)
        home.add_child(instance=blog)
        blog.save_revision()
    _grant(blog)
    for locale in Locale.objects.exclude(language_code=DEFAULT_LANGUAGE):
        if not HomePage.objects.filter(locale=locale).exists():
            continue
        translation = blog.get_translation_or_none(locale)
        if translation is None:
            translation = blog.copy_for_translation(locale, copy_parents=False).specific
            translation.title = TITLES.get(locale.language_code, TITLES[DEFAULT_LANGUAGE])
            translation.draft_title = translation.title
            translation.save()  # the row too: a publish from the row must not bring back "Blog"
            translation.save_revision()
        _grant(translation)
    return blog


def blog_page_id() -> int | None:
    """The English blog page's id for menu page links (hidden by the API while it's a draft)."""
    return (
        BlogIndexPage.objects.filter(locale__language_code=DEFAULT_LANGUAGE)
        .values_list("pk", flat=True)
        .first()
    )
