"""Slice 018b US2 (research R8): the demo seeds write their Hindi text onto existing untranslated
copies (as the admin makes them), stay idempotent, and leave both languages complete."""

import pytest
from django.core.management import call_command

from blog.models import Author, BlogCategory
from core.translations import ensure_all_copies
from courses.models import Instructor, LearningPath, Subject, Tag

pytestmark = pytest.mark.django_db


def counts() -> tuple[int, ...]:
    return tuple(
        m.objects.count() for m in (Subject, Tag, Instructor, LearningPath, BlogCategory, Author)
    )


def test_seeds_run_twice_and_keep_their_hindi_text():
    first: tuple[int, ...] = ()
    for run in range(2):
        call_command("seed_cms", verbosity=0)
        call_command("seed_courses", verbosity=0)
        call_command("seed_blog", verbosity=0)
        if run == 0:
            first = counts()
    assert counts() == first

    assert Subject.objects.get(slug="mathematics", locale__language_code="hi").name == "गणित"
    assert BlogCategory.objects.get(slug="maths", locale__language_code="hi").name == "गणित"
    asha = Author.objects.get(slug="asha-verma", locale__language_code="hi")
    assert asha.bio == "पढ़ाई की आदतों पर लिखती हैं।"
    # seeds make some English-only tags; the deploy backfill completes both languages, and a later
    # seed run keeps the Hindi text it wrote
    ensure_all_copies()
    call_command("seed_courses", verbosity=0)
    call_command("seed_blog", verbosity=0)
    assert Subject.objects.get(slug="mathematics", locale__language_code="hi").name == "गणित"
    for model in (Subject, Tag, Instructor, LearningPath, BlogCategory, Author):
        assert (
            model.objects.filter(locale__language_code="en").count()
            == model.objects.filter(locale__language_code="hi").count()
        ), model.__name__


def test_a_seed_fills_the_copy_the_admin_made():
    """A subject created in the admin got a Hindi copy in English; the seed writes its Hindi."""
    from wagtail.models import Locale

    from core.translations import on_admin_create

    english = Subject.objects.create(
        locale=Locale.objects.get(language_code="en"), name="Mathematics", slug="mathematics"
    )
    on_admin_create(english)
    call_command("seed_cms", verbosity=0)
    call_command("seed_courses", verbosity=0)

    assert Subject.objects.get(slug="mathematics", locale__language_code="hi").name == "गणित"
