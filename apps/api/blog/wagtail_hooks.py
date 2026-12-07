"""Blog admin: a "Blog" menu for categories and authors (articles live in the page explorer)."""

from __future__ import annotations

from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem
from wagtail.models import TaskState
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet, SnippetViewSetGroup

from workspace import attention, quick_actions

from .models import ArticlePage, Author, BlogCategory, BlogIndexPage


class BlogCategoryViewSet(SnippetViewSet):
    model = BlogCategory
    icon = "folder-open-inverse"
    list_display = ["name", "slug", "sort_order", "locale"]
    search_fields = ["name", "slug"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    menu_label = "Categories"


class AuthorViewSet(SnippetViewSet):
    model = Author
    icon = "user"
    list_display = ["name", "slug", "locale"]
    search_fields = ["name", "slug"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    menu_label = "Authors"


NEW_ARTICLE = {"en": "New article (English)", "hi": "New article (Hindi)"}


def new_article(request: HttpRequest, language: str) -> HttpResponse:
    """Wagtail's add form for an article under that language's blog (a Writer's way in)."""
    blog = BlogIndexPage.objects.filter(locale__language_code=language).first()
    if blog is None or not blog.permissions_for_user(request.user).can_add_subpage():
        raise PermissionDenied
    return redirect("wagtailadmin_pages:add", "blog", "articlepage", blog.pk)


@hooks.register("register_admin_urls")
def blog_admin_urls() -> list[Any]:
    return [path("blog/new/<str:language>/", new_article, name="blog_new_article")]


class NewArticleItem(MenuItem):
    def is_shown(self, request: HttpRequest) -> bool:
        return request.user.has_perm("wagtailadmin.access_admin") and any(
            blog.permissions_for_user(request.user).can_add_subpage()
            for blog in BlogIndexPage.objects.all()
        )


class BlogSnippets(SnippetViewSetGroup):
    menu_label = "Blog"
    menu_name = "blog"
    menu_icon = "doc-full"
    menu_order = 260
    items = (BlogCategoryViewSet, AuthorViewSet)

    def get_submenu_items(self) -> list[Any]:
        new = [
            NewArticleItem(
                label, reverse("blog_new_article", args=[code]), icon_name="plus", order=n - 10
            )
            for n, (code, label) in enumerate(NEW_ARTICLE.items())
        ]
        return [*new, *super().get_submenu_items()]


register_snippet(BlogSnippets)


# ── Waiting work (slice 015 registry): articles submitted for review ──────────────────────────


def articles_to_review(user: Any) -> int:
    """Articles in review whose current step this user may approve (Wagtail's own rule)."""
    return (
        TaskState.objects.reviewable_by(user)
        .filter(
            status=TaskState.STATUS_IN_PROGRESS,
            workflow_state__content_type=ContentType.objects.get_for_model(ArticlePage),
        )
        .count()
    )


def can_publish_articles(user: Any) -> bool:
    if not user.is_active:
        return False
    return any(
        blog.permissions_for_user(user).can_publish() for blog in BlogIndexPage.objects.all()
    )


attention.register(
    key="articles",
    label="Articles to review",
    icon="doc-full",
    order=25,  # after suggested questions
    count=articles_to_review,
    allowed=can_publish_articles,
    url=lambda: reverse("wagtailadmin_reports:workflow_tasks"),
)


# ── Dashboard quick actions (slice 018c US4): the same check as "New article" in the menu ─────


def _new_article_url(language: str) -> Any:
    def url(request: Any) -> str | None:
        blog = BlogIndexPage.objects.filter(locale__language_code=language).first()
        if blog is None or not blog.permissions_for_user(request.user).can_add_subpage():
            return None
        return reverse("blog_new_article", args=[language])

    return url


for _order, _language in enumerate(("en", "hi")):
    quick_actions.register(
        key=f"article-{_language}",
        label=NEW_ARTICLE[_language],
        icon="doc-full",
        order=10 + _order,
        url=_new_article_url(_language),
    )
