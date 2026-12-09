"""Settings → Profile questions (slice 019 US4, research R9): Super Admin and Admin only.

A plain Wagtail list and form over `ProfileQuestion` with its choices inline. Saves write the
Wagtail log and auditlog (`apps.py`). Nothing is deleted: a question or choice is archived, so
members' answers keep their meaning (deletion is refused even for Super Admins).
"""

from __future__ import annotations

from typing import Any

from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel, ObjectList
from wagtail.permission_policies import ModelPermissionPolicy
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from .models import ProfileQuestion

KEY_FIXED = "A key can't change once saved: members' answers are stored under it."
ARCHIVE_INSTEAD = "Choices aren't deleted: tick “Archived” to stop offering it."


class ProfileQuestionForm(WagtailAdminModelForm):
    """`key` and `kind` are chosen once; an existing choice keeps its key and is archived, not
    deleted."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            for name in ("key", "kind"):
                if name in self.fields:
                    self.fields[name].disabled = True
                    self.fields[name].help_text = (
                        KEY_FIXED if name == "key" else "Set when created."
                    )

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        choices = self.formsets["choices"]
        choices.is_valid()  # the parent is cleaned before its formsets: clean the choices now
        for form in choices.forms:
            if not form.instance.pk:
                continue
            if getattr(form, "cleaned_data", {}).get("DELETE"):
                form.add_error(None, ARCHIVE_INSTEAD)
                self.add_error(None, ARCHIVE_INSTEAD)
            elif "key" in form.changed_data:
                form.add_error("key", KEY_FIXED)
                self.add_error(None, KEY_FIXED)
        return cleaned


class NoDeletePolicy(ModelPermissionPolicy):
    def user_has_permission(self, user: Any, action: str) -> bool:
        if action == "delete":
            return False
        return bool(super().user_has_permission(user, action))

    def user_has_any_permission(self, user: Any, actions: Any) -> bool:
        return any(self.user_has_permission(user, action) for action in actions)


class ProfileQuestionViewSet(SnippetViewSet):
    model = ProfileQuestion
    icon = "form"
    menu_label = "Profile questions"
    menu_name = "profile-questions"
    add_to_settings_menu = True
    list_display = ["label_en", "key", "kind", "sort_order", "archived"]
    list_filter = ["archived", "kind"]
    search_fields = ["label_en", "label_hi", "key"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    edit_handler = ObjectList(
        [
            MultiFieldPanel(
                [FieldPanel("key"), FieldPanel("kind"), FieldPanel("sort_order")],
                heading="Question",
            ),
            MultiFieldPanel(
                [
                    FieldPanel("label_en"),
                    FieldPanel("label_hi"),
                    FieldPanel("hint_en"),
                    FieldPanel("hint_hi"),
                    FieldPanel("max_length"),
                ],
                heading="Wording (Hindi left blank shows the English)",
            ),
            MultiFieldPanel(
                [FieldPanel("shown_if"), FieldPanel("archived")],
                heading="When it is asked",
            ),
            InlinePanel(
                "choices",
                heading="Choices (for “One choice” and “Several choices”)",
                label="choice",
                panels=[
                    FieldPanel("key"),
                    FieldPanel("label_en"),
                    FieldPanel("label_hi"),
                    FieldPanel("archived"),
                ],
            ),
        ],
        base_form_class=ProfileQuestionForm,
    )

    @property
    def permission_policy(self) -> NoDeletePolicy:
        return NoDeletePolicy(self.model)


register_snippet(ProfileQuestionViewSet)
