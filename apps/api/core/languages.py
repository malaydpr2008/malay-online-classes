"""The two-way language rule (slice 018d, research R1; owner 2026-12-08: no content is lost for
language).

An *item* is one piece of content, identified across languages by its `translation_key`; it has one
version per language it was written in. Wherever a reader's language is missing, the other version
stands in, both ways:

- `lead(queryset)` keeps one row per item from a queryset of public candidates in any language: the
  English row when the item has one among the candidates, otherwise the row that exists. Rows carry
  `shown_language`. Works for pages and translatable snippets alike.
- `serve(objects, language)` gives, per item, the version a reader of `language` sees: their own
  when it is live, otherwise the object given, with `fallback=True`.

Every public read of content goes through these (directly or through `courses.public`, `qa.public`,
`cms.paths`); `core/tests/test_no_lost_content.py` checks that none drops a language.
"""

from __future__ import annotations

from collections.abc import Iterable
from functools import cache
from typing import Any, cast

from django.conf import settings
from django.db.models import Exists, F, Min, Model, OuterRef, Q, QuerySet

DEFAULT_LANGUAGE: str = settings.LANGUAGE_CODE


@cache
def _locale_codes() -> dict[int, str]:
    from wagtail.models import Locale

    return dict(Locale.objects.values_list("pk", "language_code"))


def language_of_locale(locale_id: int) -> str:
    codes = _locale_codes()
    if locale_id not in codes:  # a locale created after the first lookup (tests)
        _locale_codes.cache_clear()
        codes = _locale_codes()
    return codes[locale_id]


def locale_id_of(language: str) -> int | None:
    for pk, code in _locale_codes().items():
        if code == language:
            return pk
    _locale_codes.cache_clear()
    return next((pk for pk, code in _locale_codes().items() if code == language), None)


def shown_language(obj: Any) -> str:
    """The language of a version (pages and translatable snippets)."""
    return language_of_locale(obj.locale_id)


def lead[M: Model](queryset: QuerySet[M]) -> QuerySet[M]:
    """One row per item: the English candidate, else the item's other candidate (annotated
    `shown_language`). The anti-join uses the same queryset, so "candidate" means whatever public
    rule the caller already applied (live, own section live, playable video…)."""
    english = queryset.filter(
        translation_key=OuterRef("translation_key"), locale__language_code=DEFAULT_LANGUAGE
    )
    rows = queryset.filter(
        Q(locale__language_code=DEFAULT_LANGUAGE) | ~Exists(english.values("pk"))
    ).annotate(shown_language=F("locale__language_code"))
    return cast("QuerySet[M]", rows)


def _is_draftable(model: type[Model]) -> bool:
    return any(field.name == "live" for field in model._meta.get_fields())


def serve(objects: Iterable[Any], language: str) -> dict[Any, tuple[Any, bool]]:
    """translation_key → (version to show a reader of `language`, fallback?). One query per model.

    The reader's own version is used when it exists (and is live, for pages and draftable
    snippets); otherwise the object given stands in with `fallback=True`."""
    given = [obj for obj in objects if obj is not None]
    result: dict[Any, tuple[Any, bool]] = {}
    missing: dict[type[Any], list[Any]] = {}
    for obj in given:
        if shown_language(obj) == language:
            result[obj.translation_key] = (obj, False)
        else:
            result[obj.translation_key] = (obj, True)
            missing.setdefault(type(obj), []).append(obj.translation_key)
    for model, keys in missing.items():
        found = model._default_manager.filter(
            translation_key__in=keys, locale__language_code=language
        )
        if _is_draftable(model):
            found = found.filter(live=True)
        for translation in found:
            result[translation.translation_key] = (translation, False)
    return result


def serve_one(obj: Any, language: str) -> tuple[Any, bool]:
    return serve([obj], language)[obj.translation_key]


def versions[M: Model](model: type[M], key: Any, *, live_only: bool = True) -> list[M]:
    """Every version of an item, English first."""
    found = model._default_manager.filter(translation_key=key).select_related("locale")
    if live_only and _is_draftable(model):
        found = found.filter(live=True)
    return sorted(found, key=lambda obj: shown_language(obj) != DEFAULT_LANGUAGE)


def lead_version(obj: Any) -> Any:
    """The version that defines an item's address: the live English one, else the live one given
    (or `obj` itself when nothing is live, e.g. a draft being previewed)."""
    model = type(obj)
    draftable = _is_draftable(model)
    if shown_language(obj) == DEFAULT_LANGUAGE and (not draftable or obj.live):
        return obj
    found = model._default_manager.filter(translation_key=obj.translation_key)
    if draftable:
        found = found.filter(live=True)
    live = sorted(found, key=lambda version: shown_language(version) != DEFAULT_LANGUAGE)
    if not live:
        return obj
    same = next((version for version in live if version.pk == obj.pk), None)
    english = live[0] if shown_language(live[0]) == DEFAULT_LANGUAGE else None
    return english or same or live[0]


def anchors(model: type[Model], keys: Iterable[Any]) -> dict[Any, int]:
    """translation_key → the pk of the item's first-created version, live or not: where likes,
    comments, bookmarks and progress rows point (slice 018d). For content made before 018d that is
    the English page, as before; for an item written in Hindi first it stays the Hindi page when an
    English version arrives, so nothing moves. One query."""
    keys = list(keys)
    if not keys:
        return {}
    rows = (
        model._default_manager.filter(translation_key__in=keys)
        .order_by()  # a default ordering (Page: path) would split the GROUP BY
        .values("translation_key")
        .annotate(first=Min("pk"))
        .values_list("translation_key", "first")
    )
    return {key: int(first) for key, first in rows}


def anchor_of(obj: Any) -> int:
    """The anchor pk of one version's item (see `anchors`)."""
    model = getattr(obj, "specific_class", None) or type(obj)
    return anchors(model, [obj.translation_key]).get(obj.translation_key, int(obj.pk))


def next_anchor(obj: Any) -> int | None:
    """When `obj` is deleted: the pk its item's rows move to (the oldest other version), or None
    when `obj` was the item's last version or not its anchor (rows elsewhere stay put)."""
    model = getattr(obj, "specific_class", None) or type(obj)
    others = model._default_manager.filter(translation_key=obj.translation_key).exclude(pk=obj.pk)
    first = others.order_by("pk").values_list("pk", flat=True).first()
    if first is None or first < obj.pk:
        return None
    return int(first)
