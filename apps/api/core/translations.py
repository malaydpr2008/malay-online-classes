"""Every author, category, tag, subject, instructor, learning path and testimonial exists in every
language.

A Hindi page can choose only Hindi versions of translatable snippets, so an item created in the
admin in one language left the other language's choosers empty (slice 018b,
`docs/03-domain-model.md` § Hindi copies of snippets). Creating an item in the admin now creates its
missing copies at once (Wagtail's `after_create_snippet` hook, in `core/wagtail_hooks.py`: it runs
once the item **and its child rows** are saved, which a `post_save` signal does not see, e.g. a
learning path's courses) (text copied as it is, translated later by editors), and
`ensure_all_copies()` (run by `setup_site` on every deploy, and `manage.py ensure_translations`)
fills the gaps of existing items. A copy is never overwritten (FR-008). Copies use
`copy_for_translation`, as the seeds always did (research R8): editors change the copy in the
ordinary snippet form, and nothing re-syncs it from the source.

Each copy is audit-logged (`wagtail.create`, constitution VI): inside an admin save Wagtail's log
context names the editor; the backfill has no user.
"""

import logging
from collections.abc import Iterable
from typing import Any

from django.apps import apps
from django.db import IntegrityError, transaction
from wagtail.log_actions import log
from wagtail.models import Locale

logger = logging.getLogger(__name__)

# model label → the short name used in counts (and the order they are reported in)
COPIED_SNIPPETS: dict[str, str] = {
    "blog.Author": "author",
    "blog.BlogCategory": "category",
    "courses.Tag": "tag",
    "courses.Subject": "subject",
    "courses.Instructor": "instructor",
    "courses.LearningPath": "path",
    "cms.Testimonial": "testimonial",
}


def copied_models() -> list[Any]:
    return [apps.get_model(label) for label in COPIED_SNIPPETS]


def ensure_copies(instance: Any, locales: Iterable[Locale] | None = None) -> tuple[int, int]:
    """Create `instance`'s missing translations; return (created, skipped).

    A copy that can't be saved (a concurrent save made it first, or another item already uses its
    slug in that language) is skipped and logged by model and id, never with its text.
    """
    created = skipped = 0
    targets = Locale.objects.exclude(pk=instance.locale_id) if locales is None else locales
    for locale in targets:
        if locale.pk == instance.locale_id or instance.get_translation_or_none(locale) is not None:
            continue
        try:
            with transaction.atomic():
                copy = instance.copy_for_translation(locale)
                copy.save()
                log(copy, "wagtail.create")
        except IntegrityError:
            skipped += 1
            logger.warning(
                "snippet_copy_skipped",
                extra={
                    "model": instance._meta.label,
                    "pk": instance.pk,
                    "locale": locale.language_code,
                },
            )
            continue
        created += 1
    return created, skipped


def ensure_all_copies() -> dict[str, int]:
    """Backfill: one copy per missing (item, language). Running it again creates nothing more."""
    locales = list(Locale.objects.all())
    counts = {name: 0 for name in COPIED_SNIPPETS.values()}
    counts["skipped"] = 0
    for label, name in COPIED_SNIPPETS.items():
        model = apps.get_model(label)
        for instance in model.objects.order_by("pk"):
            created, skipped = ensure_copies(instance, locales)
            counts[name] += created
            counts["skipped"] += skipped
    return counts


def describe(counts: dict[str, int]) -> str:
    """One line for the commands: `created N copies (author A, …), skipped S`."""
    parts = ", ".join(f"{name} {counts[name]}" for name in COPIED_SNIPPETS.values())
    total = sum(counts[name] for name in COPIED_SNIPPETS.values())
    return f"created {total} copies ({parts}), skipped {counts['skipped']}"


def translate_copy(source: Any, locale: Locale, **fields: Any) -> Any:
    """For seeds: the copy in `locale` (made now if missing), with `fields` written while it is
    untranslated.

    "Untranslated" means every given field still holds the source's value, as a fresh copy does; a
    copy someone already translated is left alone, so seeds stay idempotent and never undo an
    editor's work.
    """
    copy = source.get_translation_or_none(locale)
    if copy is None:
        copy = source.copy_for_translation(locale)
    elif any(getattr(copy, name) != getattr(source, name) for name in fields):
        return copy
    for name, value in fields.items():
        setattr(copy, name, value)
    copy.save()
    return copy


def on_admin_create(instance: Any) -> None:
    """Called by the admin after an item (with its child rows) was created."""
    if instance._meta.label in COPIED_SNIPPETS:
        ensure_copies(instance)
