"""Every list in the workspace can be searched (slice 018c US2, FR-006, FR-008, SC-002).

The guard walks every registered snippet list, so a list added in a later slice without search fails
here by name. The per-list tests search a created item by part of its name through the list page.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from django.urls import reverse
from django.utils import timezone
from wagtail.snippets.models import get_snippet_models

from accounts import roles
from blog.models import Author, BlogCategory
from cms.models import Announcement, NavigationMenu, SavedBlock, Testimonial
from cms.tests.factories import staff_client
from courses.models import Instructor, LearningPath, Subject, Tag
from videos.models import VideoAsset

pytestmark = pytest.mark.django_db

# Permanent, explained exceptions only
NO_SEARCH = {
    "cms.footer": "one footer per language: nothing to search by",
}


def _label(model: Any) -> str:
    return model._meta.label_lower


def test_every_snippet_list_searches() -> None:
    missing = [
        _label(model)
        for model in get_snippet_models()
        if _label(model) not in NO_SEARCH and not model.snippet_viewset.search_fields
    ]
    assert missing == [], f"snippet lists without search_fields: {missing}"


def test_exceptions_still_exist() -> None:
    labels = {_label(model) for model in get_snippet_models()}
    assert set(NO_SEARCH) <= labels


def _soon(days: int) -> Any:
    return timezone.now() + timedelta(days=days)


def _saved_block(name: str) -> SavedBlock:
    return SavedBlock.objects.create(
        name=name,
        content=[{"type": "divider", "value": {"style": "dots"}}],
        live=True,
    )


MAKERS: dict[type, Callable[[str], Any]] = {
    Subject: lambda name: Subject.objects.create(name=name, slug=name.lower().replace(" ", "-")),
    Tag: lambda name: Tag.objects.create(name=name, slug=name.lower().replace(" ", "-")),
    Instructor: lambda name: Instructor.objects.create(name=name),
    LearningPath: lambda name: LearningPath.objects.create(
        title=name, slug=name.lower().replace(" ", "-")
    ),
    Testimonial: lambda name: Testimonial.objects.create(name=name, quote="Very good classes."),
    Announcement: lambda name: Announcement.objects.create(message=name, ends_at=_soon(5)),
    SavedBlock: _saved_block,
    BlogCategory: lambda name: BlogCategory.objects.create(
        name=name, slug=name.lower().replace(" ", "-")
    ),
    Author: lambda name: Author.objects.create(name=name, slug=name.lower().replace(" ", "-")),
    VideoAsset: lambda name: VideoAsset.objects.create(title=name),
}


def _list_url(model: Any) -> str:
    return reverse(model.snippet_viewset.get_url_name("list"))


# Partner institute is one record per language (like Footer): the guard checks its search, a
# second record can't exist for this test.


@pytest.fixture
def admin() -> Any:
    return staff_client("search-admin@example.com", roles.ADMIN)


@pytest.mark.parametrize("model", list(MAKERS), ids=lambda model: model.__name__)
def test_list_finds_an_item_by_part_of_its_name(admin: Any, model: Any) -> None:
    MAKERS[model]("Zebra Crossing One")
    MAKERS[model]("Mango Tree Two")
    response = admin.get(_list_url(model), {"q": "ebra cro"})
    assert response.status_code == 200
    html = response.content.decode()
    assert "Zebra Crossing One" in html
    assert "Mango Tree Two" not in html


def test_navigation_menus_search_by_key(admin: Any) -> None:
    NavigationMenu.objects.get_or_create(key=NavigationMenu.Key.HEADER)
    response = admin.get(_list_url(NavigationMenu), {"q": "head"})
    assert response.status_code == 200
    assert "Header" in response.content.decode()


def test_hindi_names_are_found(admin: Any) -> None:
    from wagtail.models import Locale

    hindi = Locale.objects.get_or_create(language_code="hi")[0]
    Subject.objects.create(name="गणित अभ्यास", slug="ganit-abhyas", locale=hindi)
    response = admin.get(_list_url(Subject), {"q": "गणित", "locale": "hi"})
    assert "गणित अभ्यास" in response.content.decode()
