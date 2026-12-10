"""What the staff lists and forms of posts, events and saved texts share (slice 022 research R9).

The lesson of slice 021: every list row has a button named after its next step, every page leads
back to its list, and the save button of a form says where the send buttons are.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from django import forms
from django.db.models import QuerySet
from django.http import HttpRequest
from django.urls import reverse
from django.utils.functional import cached_property
from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.menu import MenuItem
from wagtail.admin.ui.tables import BulkActionsCheckboxColumn, Column
from wagtail.permission_policies import ModelPermissionPolicy
from wagtail.snippets.action_menu import SaveMenuItem
from wagtail.snippets.views.snippets import IndexView

from . import access, markup, posts
from .models import RUN_TELEGRAM, Event, Post, SavedText

TEXT_LIMIT, CAPTION_LIMIT = 4096, 1024


def allowed(user: Any) -> bool:
    return bool(user.is_active and user.has_perm(RUN_TELEGRAM) and access.configured())


# ── Addresses ────────────────────────────────────────────────────────────────────────────────


def snippet_url(model: Any, name: str, *args: Any) -> str:
    return reverse(model.snippet_viewset.get_url_name(name), args=args)


def event_url(event: Event) -> str:
    return reverse("telegram:event", args=[event.pk])


def post_url(post: Post) -> str:
    """Where staff see what became of it: an event's posts are on the event's page."""
    if post.event_id:
        return reverse("telegram:event", args=[post.event_id])
    return reverse("telegram:post", args=[post.pk])


def list_url(post: Post) -> str:
    return reverse("telegram:messages") if post.for_members else snippet_url(Post, "list")


def write_url(*, members: bool = False, text: SavedText | None = None, words: str = "") -> str:
    """The form for a new post or message, with a saved text in it if one is given."""
    asked = [
        *(["to=members"] if members else []),
        *([f"text={text.pk}"] if text else []),
        *([f"words={words}"] if words else []),
    ]
    url = snippet_url(Post, "add")
    return f"{url}?{'&'.join(asked)}" if asked else url


# ── Permission ───────────────────────────────────────────────────────────────────────────────


class OnePermission(ModelPermissionPolicy):
    """`run_telegram` for everything; `keeps(instance)`: what can't be deleted yet."""

    def __init__(self, model: Any, keeps: Callable[[Any], bool] = lambda instance: False) -> None:
        super().__init__(model)
        self.keeps = keeps

    def user_has_permission(self, user: Any, action: str) -> bool:
        return allowed(user)

    def user_has_any_permission(self, user: Any, actions: Any) -> bool:
        return allowed(user)

    def user_has_permission_for_instance(self, user: Any, action: str, instance: Any) -> bool:
        if action == "delete" and self.keeps(instance):
            return False
        return allowed(user)

    def user_has_any_permission_for_instance(self, user: Any, actions: Any, instance: Any) -> bool:
        return any(self.user_has_permission_for_instance(user, a, instance) for a in actions)

    def instances_user_has_any_permission_for(self, user: Any, actions: Any) -> QuerySet[Any]:
        return self.model.objects.all() if allowed(user) else self.model.objects.none()


class RunMenuItem(MenuItem):
    """Hidden without the permission, and without a bot (021 FR-002)."""

    def is_shown(self, request: Any) -> bool:
        return allowed(request.user)


# ── Lists ────────────────────────────────────────────────────────────────────────────────────


class PlainIndexView(IndexView):
    @cached_property
    def columns(self) -> list[Any]:
        """No tick boxes: their Delete can't take a post out of the chats. The item's page can."""
        return [c for c in super().columns if not isinstance(c, BulkActionsCheckboxColumn)]


class NextStepColumn(Column):
    """A button to the item's page, named after what is to be done there."""

    cell_template_name = "telegram/next_step_cell.html"

    def __init__(
        self,
        step: Callable[[Any], str],
        url: Callable[[Any], str],
        name: Callable[[Any], str],
        main: Callable[[Any], bool],
    ) -> None:
        super().__init__("next", label="Next step", accessor=step)
        self.url, self.item_name, self.main = url, name, main

    def get_cell_context_data(self, instance: Any, parent_context: Any) -> Any:
        context = super().get_cell_context_data(instance, parent_context)
        context.update(
            url=self.url(instance), name=self.item_name(instance), main=self.main(instance)
        )
        return context


# ── Forms ────────────────────────────────────────────────────────────────────────────────────


class WithTargets(WagtailAdminModelForm):
    """The chats and topics a post or an event is for."""

    targets = forms.MultipleChoiceField(
        label="Send to",
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Groups, channels and topics where the bot may post.",
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if "targets" not in (self._meta.fields or ()):
            del self.fields["targets"]  # already sent: the chats can't change
        else:
            field: Any = self.fields["targets"]
            field.choices = [(t.key, t.label) for t in posts.available_targets()]


def too_long(length: int, limit: int) -> str:
    return (
        f"Telegram allows {limit:,} characters here. This has {length:,}: shorten it by "
        f"{length - limit:,}."
    )


def length_of(rich_text: str | None) -> int:
    return markup.convert(rich_text or "").length


class SaveItem(SaveMenuItem):
    """The form has no send buttons, so its one button says where they are."""

    template_name = "telegram/save_post.html"
    words = {Post: "Save and go to sending", Event: "Save and go to announcing"}

    def get_context_data(self, parent_context: Any) -> Any:
        context = super().get_context_data(parent_context)
        instance = context.get("instance")
        is_open = instance is None or instance.is_open
        context["words"] = self.words[context["model"]] if is_open else "Save"
        return context


def name_the_save_button(menu_items: list[Any], request: HttpRequest, context: Any) -> None:
    if context["model"] in SaveItem.words:
        menu_items[:] = [
            SaveItem(order=item.order) if item.name == "action-save" else item
            for item in menu_items
        ]


class OpensItsPage:
    """After saving, the item's own page with the send buttons."""

    object: Any
    success_message: str
    page_url: Callable[[Any], str]

    def get_success_message(self, instance: Any = None) -> str:
        return self.success_message

    def get_success_url(self) -> str:
        return type(self).page_url(self.object)

    def get_success_buttons(self) -> list[Any]:
        return []
