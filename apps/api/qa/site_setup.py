"""The answers section page (research R2), shared by `seed_qa`, `seed_cms` and the tests."""

from __future__ import annotations

from django.db import transaction
from wagtail.models import Locale

from cms.models import HomePage
from cms.paths import DEFAULT_LANGUAGE
from cms.site_setup import ensure_translation

from .models import AnswersIndexPage

TITLES = {"en": "Answers", "hi": "उत्तर"}


@transaction.atomic
def ensure_answers_index() -> AnswersIndexPage:
    """The live English answers section under the English home, plus its live translations."""
    index = AnswersIndexPage.objects.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    if index is None:
        home = HomePage.objects.get(locale__language_code=DEFAULT_LANGUAGE)
        index = AnswersIndexPage(title=TITLES["en"], slug="answers")
        home.add_child(instance=index)
        index.save_revision().publish()
    for locale in Locale.objects.exclude(language_code=DEFAULT_LANGUAGE):
        if HomePage.objects.filter(locale=locale).exists():
            ensure_translation(
                index, locale.language_code, title=TITLES.get(locale.language_code, "Answers")
            )
    return index
