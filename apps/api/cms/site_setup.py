"""Page-tree setup shared by `seed_cms` and the tests: the English HomePage is the site root."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from wagtail.models import Locale, Page, Site

from .models import HomePage
from .paths import DEFAULT_LANGUAGE


def remove_welcome_page() -> None:
    """Wagtail's install creates a plain "Welcome to your new Wagtail site!" page; never served."""
    Page.objects.filter(
        depth=2, content_type__app_label="wagtailcore", content_type__model="page"
    ).delete()


@transaction.atomic
def ensure_home(
    title: str, body: Any, *, seo_title: str = "", search_description: str = ""
) -> HomePage:
    """The live English HomePage at the root, set as the default Site's root page."""
    home = HomePage.objects.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    if home is None:
        remove_welcome_page()  # frees the slug "home" (its Site row is recreated below)
        home = HomePage(
            title=title,
            slug="home",
            locale=Locale.objects.get(language_code=DEFAULT_LANGUAGE),
            body=body,
            seo_title=seo_title,
            search_description=search_description,
        )
        Page.get_first_root_node().add_child(instance=home)
        home.save_revision().publish()
    Site.objects.update_or_create(
        is_default_site=True,
        defaults={
            "root_page": home,
            "hostname": "localhost",
            "port": 80,
            "site_name": "Malay Online Classes",
        },
    )
    return home


def ensure_translation(page: Page, language: str, **fields: Any) -> Page:
    """A live translation of `page` with the given (translated) field values; created once."""
    locale = Locale.objects.get(language_code=language)
    translation = page.get_translation_or_none(locale)
    if translation is None:
        translation = page.copy_for_translation(locale, copy_parents=False)
        translation = translation.specific
        for name, value in fields.items():
            setattr(translation, name, value)
        translation.save_revision().publish()
    return translation.specific


def ensure_saved_block_review() -> None:
    """Saved blocks go through "Review before publishing" (slice 018a; cms.0021 links it first)."""
    from django.contrib.contenttypes.models import ContentType
    from wagtail.models import Workflow, WorkflowContentType

    from .models import SavedBlock

    workflow = Workflow.objects.filter(name="Review before publishing", active=True).first()
    if workflow is None:
        return
    WorkflowContentType.objects.get_or_create(
        content_type=ContentType.objects.get_for_model(SavedBlock), defaults={"workflow": workflow}
    )
