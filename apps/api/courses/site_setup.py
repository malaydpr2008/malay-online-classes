"""The courses section page (research R2), shared by `seed_courses` and the tests."""

from __future__ import annotations

from django.db import transaction
from wagtail.models import Locale

from cms.models import HomePage
from cms.paths import DEFAULT_LANGUAGE
from cms.site_setup import ensure_translation

from .models import CoursesIndexPage


@transaction.atomic
def ensure_courses_index() -> CoursesIndexPage:
    """The live English courses section under the English home, plus its live translations."""
    index = CoursesIndexPage.objects.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    if index is None:
        home = HomePage.objects.get(locale__language_code=DEFAULT_LANGUAGE)
        index = CoursesIndexPage(title="Courses", slug="courses")
        home.add_child(instance=index)
        index.save_revision().publish()
    titles = {"hi": "कोर्स"}
    for locale in Locale.objects.exclude(language_code=DEFAULT_LANGUAGE):
        hi_home = HomePage.objects.filter(locale=locale).first()
        if hi_home is not None:
            ensure_translation(
                index, locale.language_code, title=titles.get(locale.language_code, "Courses")
            )
    return index
