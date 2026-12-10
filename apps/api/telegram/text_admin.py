"""Telegram → Saved texts (slice 022 US3): texts to start a post or a message from."""

from __future__ import annotations

from typing import Any

from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.menu import MenuItem
from wagtail.admin.panels import FieldPanel, HelpPanel, ObjectList
from wagtail.admin.ui.tables import Column, TitleColumn
from wagtail.snippets.views.snippets import SnippetViewSet

from .models import SavedText
from .staff import (
    TEXT_LIMIT,
    OnePermission,
    PlainIndexView,
    RunMenuItem,
    length_of,
    snippet_url,
    too_long,
    write_url,
)


class SavedTextForm(WagtailAdminModelForm):
    def clean(self) -> dict[str, Any]:
        cleaned: dict[str, Any] = super().clean()
        for name in ("body", "body_hi"):
            if (length := length_of(cleaned.get(name))) > TEXT_LIMIT:
                self.add_error(name, too_long(length, TEXT_LIMIT))
        return cleaned


class UseColumn(Column):
    """The two ways to use a text, as buttons."""

    cell_template_name = "telegram/use_text_cell.html"

    def get_cell_context_data(self, instance: Any, parent_context: Any) -> Any:
        context = super().get_cell_context_data(instance, parent_context)
        context.update(
            name=instance.name,
            post_url=write_url(text=instance),
            message_url=write_url(members=True, text=instance),
        )
        return context


class SavedTextViewSet(SnippetViewSet):
    model = SavedText
    icon = "doc-full"
    menu_label = "Saved texts"
    menu_name = "telegram-texts"
    menu_order = 294
    add_to_admin_menu = True
    index_view_class = PlainIndexView
    index_template_name = "wagtailadmin/generic/index.html"
    search_fields = ["name", "body", "body_hi"]
    search_backend_name = None
    copy_view_enabled = False
    inspect_view_enabled = False
    list_per_page = 50
    ordering = ["name"]
    edit_handler = ObjectList(
        [
            HelpPanel(
                "<p>A text you use again and again. The list then offers “Write a post with it” "
                "and “Message members with it”: the form opens with the text in it, and changing "
                "it there doesn't change it here.</p>",
                heading="How it works",
            ),
            FieldPanel("name"),
            FieldPanel("body"),
            FieldPanel("body_hi", help_text="If you like."),
        ],
        base_form_class=SavedTextForm,
    )
    list_display = [
        TitleColumn(
            "name", label="Name", get_url=lambda text: snippet_url(SavedText, "edit", text.pk)
        ),
        UseColumn("use", label="Use it", accessor="name"),
        Column("hindi", label="Hindi", accessor=lambda text: "Yes" if text.body_hi else "No"),
    ]

    @property
    def permission_policy(self) -> OnePermission:
        return OnePermission(self.model)

    @property
    def menu_item_class(self) -> type[MenuItem]:
        return RunMenuItem
