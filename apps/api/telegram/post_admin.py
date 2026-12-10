"""Telegram → Posts: the list and the form (slice 021 US1, contracts/workspace.md).

Saving never sends (FR-014): it opens the post's own page (`workspace_views.PostPage`), where staff
see it as Telegram will show it and decide. What Telegram would refuse is refused here.
"""

from __future__ import annotations

from typing import Any

import django_filters  # type: ignore[import-untyped]
from django import forms
from django.contrib import messages
from django.db import transaction
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponseBase
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.functional import cached_property
from django.utils.text import Truncator
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.menu import MenuItem
from wagtail.admin.panels import FieldPanel, HelpPanel, InlinePanel, MultiFieldPanel, ObjectList
from wagtail.admin.ui.tables import BulkActionsCheckboxColumn, Column, DateColumn, TitleColumn
from wagtail.permission_policies import ModelPermissionPolicy
from wagtail.snippets.action_menu import SaveMenuItem
from wagtail.snippets.views.snippets import (
    CreateView,
    DeleteView,
    EditView,
    IndexView,
    SnippetViewSet,
)

from . import access, markup, posts
from .models import RUN_TELEGRAM, Post

TEXT_LIMIT, CAPTION_LIMIT = 4096, 1024
Kind = Post.Kind
Status = Post.Status


def allowed(user: Any) -> bool:
    return bool(user.is_active and user.has_perm(RUN_TELEGRAM) and access.configured())


def post_url(post: Post) -> str:
    return reverse("telegram:post", args=[post.pk])


class PostPolicy(ModelPermissionPolicy):
    """One permission for everything; a post that is out must be deleted from the chats first."""

    def user_has_permission(self, user: Any, action: str) -> bool:
        return allowed(user)

    def user_has_any_permission(self, user: Any, actions: Any) -> bool:
        return allowed(user)

    def user_has_permission_for_instance(self, user: Any, action: str, instance: Any) -> bool:
        if action == "delete" and (instance.is_out or instance.status == Status.SENDING):
            return False
        return allowed(user)

    def user_has_any_permission_for_instance(self, user: Any, actions: Any, instance: Any) -> bool:
        return any(self.user_has_permission_for_instance(user, a, instance) for a in actions)

    def instances_user_has_any_permission_for(self, user: Any, actions: Any) -> QuerySet[Any]:
        return self.model.objects.all() if allowed(user) else self.model.objects.none()


class PostForm(WagtailAdminModelForm):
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

    def _rows(self, name: str) -> int | None:
        """How many photos or buttons are kept; None when this form doesn't have them."""
        formset = self.formsets.get(name)
        if formset is None:
            return None
        formset.is_valid()  # the parent is cleaned before its formsets
        kept = [getattr(form, "cleaned_data", None) for form in formset.forms]
        return len([data for data in kept if data and not data.get("DELETE")])

    def clean(self) -> dict[str, Any]:
        cleaned: dict[str, Any] = super().clean()
        kind = cleaned.get("kind") or self.instance.kind
        photos, buttons = self._rows("photos"), self._rows("buttons")
        if photos is None:  # already sent
            photos = len(self.instance.sent_files) if kind == Kind.PHOTOS else 0
        if kind in (Kind.POLL, Kind.QUIZ):
            if "question" in self.fields:
                self._clean_poll(cleaned, kind)
        elif "body" in self.fields:
            self._clean_body(cleaned, kind)
        if "kind" in self.fields:
            if kind == Kind.PHOTOS and not photos:
                self.add_error("kind", "Add at least one photo below, or choose another type.")
            if kind != Kind.PHOTOS and photos:
                self.add_error("kind", "Choose “Photos”, or remove the photos below.")
            if kind == Kind.DOCUMENT and not cleaned.get("document"):
                self.add_error("document", "Choose the document.")
        if kind == Kind.PHOTOS and photos > 1 and buttons:
            self.add_error(
                None,
                "Telegram shows no buttons under several photos. Keep one photo, or put the link "
                "in the text.",
            )
        return cleaned

    def _clean_body(self, cleaned: dict[str, Any], kind: str) -> None:
        length = markup.convert(cleaned.get("body") or "").length
        limit = TEXT_LIMIT if kind == Kind.TEXT else CAPTION_LIMIT
        if kind == Kind.TEXT and not length:
            self.add_error("body", "Write the text.")
        if length > limit:
            self.add_error(
                "body",
                f"Telegram allows {limit:,} characters here. This has {length:,}: shorten it by "
                f"{length - limit:,}.",
            )

    def _clean_poll(self, cleaned: dict[str, Any], kind: str) -> None:
        if not (cleaned.get("question") or "").strip():
            self.add_error("question", "Write the question.")
        answers = [line.strip() for line in (cleaned.get("options") or "").splitlines()]
        answers = [answer for answer in answers if answer]
        if not 2 <= len(answers) <= 12:
            self.add_error("options", "Write 2 to 12 answers, one a line.")
        if any(len(answer) > 100 for answer in answers):
            self.add_error("options", "An answer can have up to 100 characters.")
        if len(set(answers)) != len(answers):
            self.add_error("options", "Two answers are the same.")
        correct = cleaned.get("correct")
        if kind == Kind.QUIZ and not (correct and 1 <= correct <= len(answers)):
            self.add_error("correct", "Give the line number of the right answer.")


BODY = FieldPanel("body")
BUTTONS = InlinePanel(
    "buttons",
    heading="Link buttons",
    label="Button",
    max_num=6,
    panels=[FieldPanel("label"), FieldPanel("url")],
    help_text="Shown under the message, one a row. Not possible under several photos.",
)
NEXT = HelpPanel(
    "<p>Saving sends nothing. Press “Save and go to sending” at the bottom: the next page shows "
    "the post as Telegram will, with the buttons to send it to you only, to send it now or to "
    "schedule it.</p>",
    heading="How it works",
)
WRITE = ObjectList(
    [
        NEXT,
        FieldPanel("targets"),
        FieldPanel("kind"),
        BODY,
        InlinePanel(
            "photos",
            heading="Photos",
            label="Photo",
            max_num=10,
            panels=[FieldPanel("image")],
            help_text="Up to 10. Telegram shows the text under the first one.",
        ),
        FieldPanel("document"),
        MultiFieldPanel(
            [
                FieldPanel("question"),
                FieldPanel("options"),
                FieldPanel("multiple"),
                FieldPanel("correct"),
                FieldPanel("explanation"),
            ],
            heading="Poll or quiz",
            help_text="Only for the types “Poll” and “Quiz”. Votes are anonymous.",
            classname="collapsed",
        ),
        BUTTONS,
        MultiFieldPanel([FieldPanel("silent"), FieldPanel("pin")], heading="When it arrives"),
    ],
    base_form_class=PostForm,
)


def _correction(post: Post) -> Any:
    """After sending, only what Telegram lets a bot change: the text and the buttons (FR-018)."""
    is_poll = post.kind in (Kind.POLL, Kind.QUIZ)
    is_album = len(post.sent_files) > 1
    panels = [*([] if is_poll else [BODY]), *([] if is_album else [BUTTONS])]
    return ObjectList(panels, base_form_class=PostForm).bind_to_model(Post)


class SavePostItem(SaveMenuItem):
    """The form has no send buttons, so its one button says where they are."""

    template_name = "telegram/save_post.html"

    def get_context_data(self, parent_context: Any) -> Any:
        context = super().get_context_data(parent_context)
        post = context.get("instance")
        context["words"] = "Save and go to sending" if not post or post.is_open else "Save"
        return context


def name_the_save_button(menu_items: list[Any], request: HttpRequest, context: Any) -> None:
    if context["model"] is Post:
        menu_items[:] = [
            SavePostItem(order=item.order) if item.name == "action-save" else item
            for item in menu_items
        ]


class OpensThePost:
    """After saving, the post's own page."""

    object: Post
    success_message: str

    def get_success_message(self, instance: Any = None) -> str:
        return self.success_message

    def get_success_url(self) -> str:
        return post_url(self.object)

    def get_success_buttons(self) -> list[Any]:
        return []


class PostCreateView(OpensThePost, CreateView):
    success_message = (
        "Saved as a draft. Nothing was sent yet: choose below. You find this post again under "
        "Telegram → Posts."
    )

    def save_instance(self) -> Any:
        self.form.instance.author = self.request.user
        return super().save_instance()


class PostEditView(OpensThePost, EditView):
    success_message = "Saved."

    def get_panel(self) -> Any:
        return super().get_panel() if self.object.is_open else _correction(self.object)

    def get_form_class(self) -> Any:
        return self.panel.get_form_class()  # the viewset's own form always has every field

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        if self.object.status in (Status.SENDING, Status.DELETED):
            messages.warning(request, "This post can't be changed now.")
            return redirect(post_url(self.object))
        response: HttpResponseBase = super().dispatch(request, *args, **kwargs)
        return response

    def form_valid(self, form: Any) -> Any:
        """A scheduled post may have gone out while this form was open: saving the old row over it
        would lose what became of it."""
        with transaction.atomic():
            now = Post.objects.select_for_update().get(pk=self.object.pk)
            if now.status != form.instance.status:
                messages.error(
                    self.request, "This post went out while you were writing. Nothing was saved."
                )
                return redirect(post_url(now))
            response = super().form_valid(form)
            if now.is_out and form.has_changed():
                posts.change(now, "edit")
        return response


class PostDeleteView(DeleteView):
    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        """Wagtail asks here only about the model, not about this post."""
        if not self.user_has_permission_for_instance("delete", self.object):
            messages.warning(request, "Delete it from the chats first.")
            return redirect(post_url(self.object))
        response: HttpResponseBase = super().dispatch(request, *args, **kwargs)
        return response


class PostIndexView(IndexView):
    @cached_property
    def columns(self) -> list[Any]:
        """No tick boxes: their Delete can't take a post out of the chats. The post's page can."""
        return [c for c in super().columns if not isinstance(c, BulkActionsCheckboxColumn)]


class NextStepColumn(Column):
    """A button to the post's page, named after what is to be done there."""

    cell_template_name = "telegram/next_step_cell.html"

    def get_value(self, instance: Any) -> str:
        return {
            Status.DRAFT: "Send or schedule",
            Status.SCHEDULED: "Change or stop",
            Status.FAILED: "Try again",
            Status.PARTLY_FAILED: "Try again",
        }.get(instance.status, "Open")

    def get_cell_context_data(self, instance: Any, parent_context: Any) -> Any:
        context = super().get_cell_context_data(instance, parent_context)
        context.update(url=post_url(instance), post=summary(instance))
        context["main"] = instance.status == Status.DRAFT
        return context


class PostFilterSet(WagtailFilterSet):
    status = django_filters.ChoiceFilter(
        label="Show",
        method="filter_status",
        empty_label="All posts",
        choices=[
            ("draft", "Drafts"),
            ("scheduled", "Scheduled"),
            ("sent", "Sent"),
            ("failed", "With failures, not looked at"),
        ],
    )

    class Meta:
        model = Post
        fields: list[str] = []

    def filter_status(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        if value == "failed":
            return queryset.filter(pk__in=posts.failed().values("pk"))
        if value == "sent":
            return queryset.filter(status__in=(Status.SENT, Status.PARTLY_FAILED, Status.SENDING))
        return queryset.filter(status=value)


def summary(post: Post) -> str:
    """The first words of a post, for staff lists."""
    words = post.question or " ".join(markup.convert(post.body).plain.split())
    return Truncator(words).chars(80) or f"({post.get_kind_display().lower()})"


class PostViewSet(SnippetViewSet):
    model = Post
    icon = "mail"
    menu_label = "Posts"
    menu_name = "telegram-posts"
    menu_order = 291
    add_to_admin_menu = True
    index_view_class = PostIndexView
    index_template_name = "wagtailadmin/generic/index.html"  # the snippets' one adds tick boxes
    add_view_class = PostCreateView
    edit_view_class = PostEditView
    delete_view_class = PostDeleteView
    filterset_class = PostFilterSet
    search_fields = ["body", "question"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    copy_view_enabled = False
    inspect_view_enabled = False
    list_per_page = 50
    ordering = ["-created_at"]
    edit_handler = WRITE
    list_display = [
        TitleColumn(  # a plain Column is not a link, even in first place
            "summary",
            label="Post",
            accessor=summary,
            get_url=post_url,
        ),
        NextStepColumn("next", label="Next step"),
        Column("kind", label="Type", accessor=lambda post: post.get_kind_display()),
        Column("status", label="Status", accessor=lambda post: post.get_status_display()),
        Column("chats", label="Chats", accessor=lambda post: len(post.targets)),
        DateColumn("created_at", label="Written"),
    ]

    @property
    def permission_policy(self) -> PostPolicy:
        return PostPolicy(self.model)

    @property
    def menu_item_class(self) -> type[MenuItem]:
        class PostsMenuItem(MenuItem):
            def is_shown(self, request: Any) -> bool:
                return allowed(request.user)

        return PostsMenuItem
