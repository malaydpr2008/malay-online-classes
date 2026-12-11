"""Telegram → Posts: the list and the form (slice 021 US1), also the form of a message to members
(slice 022 US2, contracts/workspace.md).

Saving never sends (FR-014): it opens the post's own page (`workspace_views.PostPage`), where staff
see it as Telegram will show it and decide. What Telegram would refuse is refused here.
"""

from __future__ import annotations

from functools import cache
from typing import Any

import django_filters  # type: ignore[import-untyped]
from django.contrib import messages
from django.db import transaction
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponseBase
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.text import Truncator
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.menu import MenuItem
from wagtail.admin.panels import (
    FieldPanel,
    HelpPanel,
    InlinePanel,
    MultiFieldPanel,
    ObjectList,
    Panel,
)
from wagtail.admin.ui.tables import Column, DateColumn, TitleColumn
from wagtail.snippets.views.snippets import CreateView, DeleteView, EditView, SnippetViewSet

from . import audience, auto, markup, posts
from .models import Chat, Post, SavedText
from .staff import (
    CAPTION_LIMIT,
    TEXT_LIMIT,
    NextStepColumn,
    OnePermission,
    OpensItsPage,
    PlainIndexView,
    RunMenuItem,
    WithTargets,
    length_of,
    list_url,
    post_url,
    too_long,
    write_url,
)

Kind = Post.Kind
Status = Post.Status


class PostForm(WithTargets):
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
        length = length_of(cleaned.get("body"))
        limit = TEXT_LIMIT if kind == Kind.TEXT else CAPTION_LIMIT
        if kind == Kind.TEXT and not length:
            self.add_error("body", "Write the text.")
        if length > limit:
            self.add_error("body", too_long(length, limit))
        if "body_hi" in self.fields and (hindi := length_of(cleaned.get("body_hi"))) > limit:
            self.add_error("body_hi", too_long(hindi, limit))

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


class MessageForm(PostForm):
    """To members themselves: who, and perhaps a Hindi text; no polls (022 FR-015)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if "kind" in self.fields:
            field: Any = self.fields["kind"]
            field.choices = [
                choice for choice in Kind.choices if choice[0] not in (Kind.POLL, Kind.QUIZ)
            ]

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        if "kind" in self.fields:  # not sent yet: drawn by `AudiencePanel`, not a form field
            self.instance.audience = {
                **audience.read(self.data),
                "chats": audience.read_chats(self.data),
            }
        return cleaned


class AudiencePanel(Panel):
    class BoundPanel(Panel.BoundPanel):
        template_name = "telegram/audience_panel.html"

        def get_context_data(self, parent_context: Any = None) -> Any:
            context = super().get_context_data(parent_context)
            chosen = self.instance.audience
            inside = chosen.get("chats") or []
            context.update(
                questions=audience.questions(chosen),
                verified=chosen.get("verified"),
                chats=[(chat, chat.pk in inside) for chat in Chat.objects.in_use()],
                chats_open=bool(inside),
            )
            return context


class SavedTextsPanel(Panel):
    """On a new post: start from a saved text (022 US3)."""

    class BoundPanel(Panel.BoundPanel):
        template_name = "telegram/saved_texts_panel.html"

        def is_shown(self) -> bool:
            return self.instance.pk is None and SavedText.objects.exists()

        def get_context_data(self, parent_context: Any = None) -> Any:
            context = super().get_context_data(parent_context)
            members = self.instance.for_members
            rows = []
            for text in SavedText.objects.all():
                ways = [(text.name, write_url(members=members, text=text))]
                if text.body_hi and not members:  # members each get their own language
                    ways.append((f"{text.name}, Hindi", write_url(text=text, words="hi")))
                    ways.append((f"{text.name}, both", write_url(text=text, words="both")))
                rows += ways
            context["ways"] = rows
            return context


BODY = FieldPanel("body")
BODY_HI = FieldPanel("body_hi")
PHOTOS = InlinePanel(
    "photos",
    heading="Photos",
    label="Photo",
    max_num=10,
    panels=[FieldPanel("image")],
    help_text="Up to 10. Telegram shows the text under the first one.",
)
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
        SavedTextsPanel(heading="Start from a saved text"),
        FieldPanel("targets"),
        FieldPanel("kind"),
        BODY,
        PHOTOS,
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


@cache
def write_to_members() -> Any:
    """The panels of a message to members."""
    return ObjectList(
        [
            HelpPanel(
                "<p>Saving sends nothing. Press “Save and go to sending” at the bottom: the next "
                "page shows how many people will get it, with the buttons to send it to you only, "
                "to send it now or to schedule it. Each person gets it from the bot, in a chat of "
                "their own.</p>",
                heading="How it works",
            ),
            SavedTextsPanel(heading="Start from a saved text"),
            AudiencePanel(heading="Who gets it"),
            FieldPanel("kind"),
            BODY,
            BODY_HI,
            PHOTOS,
            FieldPanel("document"),
            BUTTONS,
            FieldPanel("silent"),
        ],
        base_form_class=MessageForm,
    ).bind_to_model(Post)


@cache
def change_automatic() -> Any:
    """The panels of a post the bot wrote (slice 023): its picture and button come from the page."""
    return ObjectList(
        [
            HelpPanel(
                "<p>The bot wrote this from the page on the website, and follows it until you "
                "change a text here. The picture and the button come from the page. Saving sends "
                "nothing.</p>",
                heading="How it works",
            ),
            FieldPanel("targets"),
            BODY,
            FieldPanel(
                "body_hi", help_text="For the chats in Hindi. Empty: they get the text above."
            ),
            MultiFieldPanel([FieldPanel("silent"), FieldPanel("pin")], heading="When it arrives"),
        ],
        base_form_class=PostForm,
    ).bind_to_model(Post)


def _words(post: Post) -> tuple[str, str]:
    return markup.convert(post.body).html, markup.convert(post.body_hi).html


def _correction(post: Post) -> Any:
    """After sending, only what Telegram lets a bot change: the text and the buttons (FR-018)."""
    is_poll = post.kind in (Kind.POLL, Kind.QUIZ)
    is_album = len(post.sent_files) > 1
    texts = [] if is_poll else [BODY, BODY_HI] if post.for_members or post.source else [BODY]
    form = MessageForm if post.for_members else PostForm
    panels = [*texts, *([] if is_album or post.source else [BUTTONS])]
    return ObjectList(panels, base_form_class=form).bind_to_model(Post)


class OfAPost(OpensItsPage):
    """A message to members has its own list; the crumbs lead there."""

    page_url = staticmethod(post_url)
    for_members: bool

    def get_breadcrumbs_items(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = super().get_breadcrumbs_items()  # type: ignore[misc]
        if self.for_members:
            posts_list = reverse(Post.snippet_viewset.get_url_name("list"))
            for item in items:
                if item["url"] == posts_list:
                    item.update(url=reverse("telegram:messages"), label="Messages to members")
        return items

    def get_form_class(self) -> Any:
        panel: Any = self.panel  # type: ignore[attr-defined]
        return panel.get_form_class()  # the viewset's own form is the one for chats


class PostCreateView(OfAPost, CreateView):
    @property
    def for_members(self) -> bool:  # type: ignore[override]
        return bool(self.request.GET.get("to") == Post.To.MEMBERS)

    @property
    def success_message(self) -> str:  # type: ignore[override]
        where = "Messages to members" if self.for_members else "Posts"
        return (
            "Saved as a draft. Nothing was sent yet: choose below. You find it again under "
            f"Telegram → {where}."
        )

    def get_panel(self) -> Any:
        return write_to_members() if self.for_members else super().get_panel()

    def get_page_subtitle(self) -> str:
        return "Message to members" if self.for_members else str(super().get_page_subtitle())

    def get_add_url(self) -> str:
        """Where the form is sent to: the same kind of form again."""
        return write_url(members=self.for_members)

    def get_initial_form_instance(self) -> Post:
        post = Post(to=Post.To.MEMBERS if self.for_members else Post.To.CHATS)
        wanted = self.request.GET.get("text", "")
        text = SavedText.objects.filter(pk=wanted).first() if wanted.isdecimal() else None
        if text is not None:
            hindi = self.request.GET.get("words", "")
            if self.for_members:
                post.body, post.body_hi = text.body, text.body_hi
            elif text.body_hi and hindi in ("hi", "both"):
                post.body = text.body_hi if hindi == "hi" else text.body + text.body_hi
            else:
                post.body = text.body
        return post

    def save_instance(self) -> Any:
        self.form.instance.author = self.request.user
        return super().save_instance()


class PostEditView(OfAPost, EditView):
    success_message = "Saved."

    @property
    def for_members(self) -> bool:  # type: ignore[override]
        return bool(self.object.for_members)

    def get_panel(self) -> Any:
        if not self.object.is_open:
            return _correction(self.object)
        if self.object.source:
            return change_automatic()
        return write_to_members() if self.for_members else super().get_panel()

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        if self.object.event_id:  # it has no text of its own: the event is changed
            return redirect(post_url(self.object))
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
            if now.follows and _words(now) != _words(form.instance):
                posts.stop_following(now)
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

    def get_success_url(self) -> str:
        return list_url(self.object)


class PostIndexView(PlainIndexView):
    def get_base_queryset(self) -> Any:
        """Posts for chats. Messages to members and events have their own lists, but what failed
        is shown together: "Needs your attention" leads here."""
        rows = super().get_base_queryset().select_related("event")
        if self.request.GET.get("status") == "failed":
            return rows
        return rows.filter(to=Post.To.CHATS, event=None)


def next_step(post: Post) -> str:
    return {
        Status.DRAFT: "Send or schedule",
        Status.SCHEDULED: "Change or stop",
        Status.SENDING: "See progress",
        Status.FAILED: "Try again",
        Status.PARTLY_FAILED: "Try again",
    }.get(Status(post.status), "Open")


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
            ("auto", "Automatic, waiting for you"),
        ],
    )

    class Meta:
        model = Post
        fields: list[str] = []

    def filter_status(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        if value == "failed":
            return queryset.filter(pk__in=posts.failed().values("pk"))
        if value == "auto":
            return queryset.filter(pk__in=auto.waiting().values("pk"))
        if value == "sent":
            return queryset.filter(status__in=(Status.SENT, Status.PARTLY_FAILED, Status.SENDING))
        return queryset.filter(status=value)


def summary(post: Post) -> str:
    """The first words of a post, for staff lists."""
    if post.event is not None:
        return f"{post.event.title}: {post.get_part_display()}"
    words = post.question or " ".join(markup.convert(post.body).plain.split())
    return Truncator(words).chars(80) or f"({post.get_kind_display().lower()})"


def _type(post: Post) -> str:
    return f"Automatic: {post.get_source_display()}" if post.source else post.get_kind_display()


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
        NextStepColumn(next_step, post_url, summary, lambda post: post.status == Status.DRAFT),
        Column("kind", label="Type", accessor=_type),
        Column("status", label="Status", accessor=lambda post: post.get_status_display()),
        Column("chats", label="Chats", accessor=lambda post: len(post.targets)),
        DateColumn("created_at", label="Written"),
    ]

    @property
    def permission_policy(self) -> OnePermission:
        """A post that is out must be deleted from the chats first."""
        return OnePermission(
            self.model, keeps=lambda post: posts.can_delete(post) or post.status == Status.SENDING
        )

    @property
    def menu_item_class(self) -> type[MenuItem]:
        return RunMenuItem
