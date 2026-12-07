"""Hindi to update (slice 018c US3, research R5): Hindi pages and Saved blocks whose English
version a person published after the Hindi one was last updated.

Nothing is stored. Everything is read from Wagtail's own log:
- the English change is the latest `wagtail.publish` entry **with a user** on the live English
  item (the YouTube sync publishes with `log_action=False` and seeds write dates directly:
  neither counts);
- the Hindi's last update is the later of its last publish (its creation entry while never
  published) and its latest "Up to date" mark, a log action of its own (`MARK_ACTION`) that
  shows in its history.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.db.models import CharField, F, OuterRef, QuerySet, Subquery
from django.db.models.functions import Cast, Coalesce, Greatest
from django.http import Http404
from django.urls import reverse
from wagtail.log_actions import log
from wagtail.models import ModelLogEntry, Page, PageLogEntry
from wagtail.permission_policies.pages import PagePermissionPolicy

from cms.models import SavedBlock

MARK_ACTION = "workspace.hindi_up_to_date"
MARK_LABEL = "Marked up to date with English"
PUBLISH = "wagtail.publish"
CREATE = "wagtail.create"
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
PAGE, SAVED_BLOCK = "page", "saved_block"
KINDS = {PAGE: "Page", SAVED_BLOCK: "Saved block"}


@dataclass(frozen=True)
class Item:
    kind: str
    hindi: Any
    english_id: int
    english_changed_at: datetime
    english_by: str
    hindi_updated_at: datetime | None
    edit_url: str
    english_url: str

    @property
    def type_label(self) -> str:
        if self.kind == SAVED_BLOCK:
            return KINDS[SAVED_BLOCK]
        return str(self.hindi.specific_class._meta.verbose_name).capitalize()


def _latest(entries: QuerySet[Any], field: str = "timestamp") -> Subquery:
    return Subquery(entries.order_by("-timestamp").values(field)[:1])


def _pages(user: Any) -> QuerySet[Page]:
    english = Page.objects.filter(
        translation_key=OuterRef("translation_key"), locale__language_code="en", live=True
    )
    person_publish = PageLogEntry.objects.filter(
        page_id=OuterRef("english_id"), action=PUBLISH, user__isnull=False
    )
    own = PageLogEntry.objects.filter(page_id=OuterRef("pk"))
    editable = PagePermissionPolicy().instances_user_has_any_permission_for(user, ["change"])
    return (
        editable.filter(locale__language_code="hi")
        .annotate(english_id=Subquery(english.values("pk")[:1]))
        .annotate(
            english_changed_at=_latest(person_publish),
            english_by_id=_latest(person_publish, "user_id"),
            hindi_updated_at=Greatest(
                Coalesce(F("last_published_at"), _latest(own.filter(action=CREATE)), EPOCH),
                Coalesce(_latest(own.filter(action=MARK_ACTION)), EPOCH),
            ),
        )
        .filter(english_changed_at__gt=F("hindi_updated_at"))
    )


def _saved_blocks(user: Any) -> QuerySet[SavedBlock]:
    if not user.has_perm("cms.change_savedblock"):
        return SavedBlock.objects.none()
    content_type = ContentType.objects.get_for_model(SavedBlock)
    english = SavedBlock.objects.filter(
        translation_key=OuterRef("translation_key"), locale__language_code="en", live=True
    )
    entries = ModelLogEntry.objects.filter(content_type=content_type)
    person_publish = entries.filter(
        object_id=Cast(OuterRef("english_id"), CharField()), action=PUBLISH, user__isnull=False
    )
    own = entries.filter(object_id=Cast(OuterRef("pk"), CharField()))
    return (
        SavedBlock.objects.filter(locale__language_code="hi")
        .annotate(english_id=Subquery(english.values("pk")[:1]))
        .annotate(
            english_changed_at=_latest(person_publish),
            english_by_id=_latest(person_publish, "user_id"),
            hindi_updated_at=Greatest(
                Coalesce(F("last_published_at"), _latest(own.filter(action=CREATE)), EPOCH),
                Coalesce(_latest(own.filter(action=MARK_ACTION)), EPOCH),
            ),
        )
        .filter(english_changed_at__gt=F("hindi_updated_at"))
    )


def count(user: Any) -> int:
    """What waits for this user: one query per kind of item (SC-004)."""
    return _pages(user).count() + _saved_blocks(user).count()


def _names(ids: set[int]) -> dict[int, str]:
    from django.contrib.auth import get_user_model

    users = get_user_model().objects.filter(pk__in=ids)
    return {user.pk: user.get_full_name() or user.email for user in users}


def waiting(user: Any) -> list[Item]:
    """Every waiting item, newest English change first."""
    pages = list(_pages(user).select_related("locale"))
    blocks = list(_saved_blocks(user))
    names = _names({row.english_by_id for row in [*pages, *blocks] if row.english_by_id})
    items = [
        Item(
            PAGE,
            page,
            page.english_id,
            page.english_changed_at,
            names.get(page.english_by_id, ""),
            page.last_published_at,
            reverse("wagtailadmin_pages:edit", args=[page.pk]),
            reverse("wagtailadmin_pages:edit", args=[page.english_id]),
        )
        for page in pages
    ]
    edit = SavedBlock.snippet_viewset.get_url_name("edit")
    items += [
        Item(
            SAVED_BLOCK,
            block,
            block.english_id,
            block.english_changed_at,
            names.get(block.english_by_id, ""),
            block.last_published_at,
            reverse(edit, args=[block.pk]),
            reverse(edit, args=[block.english_id]),
        )
        for block in blocks
    ]
    return sorted(items, key=lambda item: item.english_changed_at, reverse=True)


def mark(user: Any, kind: str, pk: int) -> Any:
    """Up to date: only for an item on this user's list (404 otherwise). Changes no content."""
    rows: QuerySet[Any] | None = {
        PAGE: _pages(user),
        SAVED_BLOCK: _saved_blocks(user),
    }.get(kind)
    found = rows.filter(pk=pk).first() if rows is not None else None
    if found is None:
        raise Http404
    instance = found.specific if kind == PAGE else found
    log(instance=instance, action=MARK_ACTION, user=user)
    return instance
