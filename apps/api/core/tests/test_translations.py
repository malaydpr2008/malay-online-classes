"""Slice 018b US2: every snippet kind Hindi pages choose exists in both languages (FR-007-010)."""

from typing import Any

import pytest
from django.core.management import call_command
from django.db import IntegrityError
from wagtail.log_actions import LogContext
from wagtail.models import Locale, ModelLogEntry

from accounts.models import User
from blog.models import Author, BlogCategory
from cms.models import Testimonial
from cms.tests.factories import staff_client
from core import translations
from core.translations import ensure_all_copies, ensure_copies, on_admin_create, translate_copy
from courses.models import Instructor, LearningPath, Subject, Tag

pytestmark = pytest.mark.django_db


def en() -> Locale:
    return Locale.objects.get(language_code="en")


def hi() -> Locale:
    return Locale.objects.get(language_code="hi")


def make(kind: str, locale: Locale, n: int = 1) -> Any:
    """One saved item of each kind (a plain save: copies come only from the admin's create hook)."""
    if kind == "author":
        return Author.objects.create(locale=locale, name=f"Asha {n}", slug=f"asha-{n}", bio="A bio")
    if kind == "category":
        return BlogCategory.objects.create(locale=locale, name=f"Art {n}", slug=f"art-{n}")
    if kind == "tag":
        return Tag.objects.create(locale=locale, name=f"Basics {n}", slug=f"basics-{n}")
    if kind == "subject":
        return Subject.objects.create(locale=locale, name=f"Maths {n}", slug=f"maths-{n}")
    if kind == "instructor":
        return Instructor.objects.create(locale=locale, name=f"Ravi {n}", bio="Teaches maths")
    if kind == "path":
        return LearningPath.objects.create(locale=locale, title=f"Start {n}", slug=f"start-{n}")
    if kind == "testimonial":
        return Testimonial.objects.create(locale=locale, quote="Great notes", name=f"Meera {n}")
    raise AssertionError(kind)


KINDS = ["author", "category", "tag", "subject", "instructor", "path", "testimonial"]
TEXT = {
    "author": "name",
    "category": "name",
    "tag": "name",
    "subject": "name",
    "instructor": "name",
    "path": "title",
    "testimonial": "quote",
}


def test_the_seven_kinds_are_registered():
    assert sorted(translations.COPIED_SNIPPETS.values()) == sorted(KINDS)


@pytest.mark.parametrize("kind", KINDS)
def test_creating_in_english_makes_one_hindi_copy_with_the_same_text(kind: str):
    item = make(kind, en())
    on_admin_create(item)

    copies = type(item).objects.filter(translation_key=item.translation_key, locale=hi())
    assert copies.count() == 1
    field = TEXT[kind]
    assert getattr(copies.get(), field) == getattr(item, field)


@pytest.mark.parametrize("kind", ["author", "tag", "testimonial"])
def test_creating_in_hindi_makes_the_english_copy(kind: str):
    item = make(kind, hi())
    on_admin_create(item)

    assert type(item).objects.filter(translation_key=item.translation_key, locale=en()).count() == 1


def test_editing_either_version_never_touches_the_other():
    author = make("author", en())
    on_admin_create(author)
    hindi = author.get_translation(hi())
    hindi.name = "आशा"
    hindi.save()

    author.name = "Asha Verma"
    author.save()

    hindi.refresh_from_db()
    assert hindi.name == "आशा"
    assert Author.objects.filter(translation_key=author.translation_key).count() == 2


def test_a_plain_save_makes_no_copy():
    tag = make("tag", en())

    assert tag.get_translation_or_none(hi()) is None


def test_other_snippets_get_no_copy():
    from django.utils import timezone

    from cms.models import Announcement

    announcement = Announcement.objects.create(locale=en(), message="Hello", ends_at=timezone.now())
    on_admin_create(announcement)

    assert announcement.get_translation_or_none(hi()) is None


def test_the_admin_create_view_copies_a_tag():
    client = staff_client("editor@example.com", "Content Editor")
    response = client.post(
        "/cms-admin/snippets/courses/tag/add/?locale=en", {"name": "Drawing", "slug": "drawing"}
    )
    assert response.status_code == 302, response.content[:500]

    tag = Tag.objects.get(slug="drawing", locale=en())
    copy = tag.get_translation(hi())
    assert copy.name == "Drawing"
    entry = ModelLogEntry.objects.get(action="wagtail.create", object_id=str(copy.pk))
    assert entry.user is not None and entry.user.email == "editor@example.com"


def test_the_admin_create_view_copies_a_path_with_its_courses():
    """The hook runs after child rows are saved: the Hindi path lists the same courses."""
    from courses.tests.factories import course, site

    site()
    algebra = course()
    client = staff_client("admin@example.com", "Admin")
    data = {
        "title": "Start here",
        "slug": "start-here",
        "description": "",
        "cover_alt": "",
        "level": "all",
        "sort_priority": "100",
        "items-TOTAL_FORMS": "1",
        "items-INITIAL_FORMS": "0",
        "items-MIN_NUM_FORMS": "1",
        "items-MAX_NUM_FORMS": "1000",
        "items-0-course": str(algebra.pk),
        "items-0-note": "",
        "items-0-ORDER": "1",
        "items-0-DELETE": "",
        "action-publish": "action-publish",
    }
    response = client.post("/cms-admin/snippets/courses/learningpath/add/?locale=en", data)
    assert response.status_code == 302, response.content[:800]

    path = LearningPath.objects.get(slug="start-here", locale=en())
    assert list(path.get_translation(hi()).items.values_list("course_id", flat=True)) == [
        algebra.pk
    ]


def test_backfill_creates_missing_copies_once_and_counts_them():
    for kind in KINDS:
        make(kind, en())

    first = ensure_all_copies()
    second = ensure_all_copies()

    assert {name: first[name] for name in KINDS} == dict.fromkeys(KINDS, 1)
    assert first["skipped"] == 0
    assert sum(second[name] for name in KINDS) == 0
    assert Tag.objects.filter(locale=hi()).count() == 1


def test_a_copy_whose_slug_is_taken_in_that_language_is_skipped():
    english = make("category", en(), n=1)
    BlogCategory.objects.create(
        locale=hi(), name="कला", slug=english.slug
    )  # another item, same slug

    counts = ensure_all_copies()

    assert counts["skipped"] == 2  # each one's copy would take the other's slug in its language
    assert english.get_translation_or_none(hi()) is None


def test_a_concurrent_copy_is_swallowed(monkeypatch: pytest.MonkeyPatch):
    tag = make("tag", en())

    def clash(self: Any, *args: Any, **kwargs: Any) -> None:
        raise IntegrityError("duplicate key value violates unique constraint")

    monkeypatch.setattr(Tag, "save", clash)
    assert ensure_copies(tag) == (0, 1)


def test_every_copy_is_audit_logged_with_the_editor():
    editor = User.objects.create_user(email="editor@example.com", password="x")
    tag = make("tag", en())
    with LogContext(user=editor):
        on_admin_create(tag)

    copy = tag.get_translation(hi())
    entries = ModelLogEntry.objects.filter(action="wagtail.create", object_id=str(copy.pk))
    assert entries.count() == 1
    assert entries.get().user == editor


def test_backfill_copies_are_logged_without_a_user():
    tag = make("tag", en())

    ensure_all_copies()

    copy = tag.get_translation(hi())
    entry = ModelLogEntry.objects.get(action="wagtail.create", object_id=str(copy.pk))
    assert entry.user is None


def test_skipped_copies_write_no_log():
    english = make("category", en())
    BlogCategory.objects.create(locale=hi(), name="कला", slug=english.slug)
    before = ModelLogEntry.objects.count()

    ensure_all_copies()

    assert ModelLogEntry.objects.count() == before


def test_translate_copy_fills_an_untranslated_copy_and_leaves_a_translated_one():
    category = make("category", en())
    on_admin_create(category)  # the copy an admin save made, still in English

    translate_copy(category, hi(), name="कला")
    assert category.get_translation(hi()).name == "कला"

    translate_copy(category, hi(), name="चित्रकला")  # already translated: untouched
    assert category.get_translation(hi()).name == "कला"


def test_ensure_translations_command_prints_the_counts(capsys: pytest.CaptureFixture[str]):
    make("tag", en())

    call_command("ensure_translations")

    out = capsys.readouterr().out
    assert "created 1 copies (author 0, category 0, tag 1," in out
    assert "skipped 0" in out
