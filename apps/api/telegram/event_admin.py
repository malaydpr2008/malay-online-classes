"""Telegram → Events: the list and the form (slice 022 US1, contracts/workspace.md).

Saving never sends: it opens the event's own page (`event_views.EventPage`). After the announcement
the chats and the picture can't change any more; everything else is corrected where it was sent.
"""

from __future__ import annotations

from typing import Any

import django_filters  # type: ignore[import-untyped]
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, QuerySet
from django.http import HttpRequest, HttpResponseBase
from django.shortcuts import redirect
from django.utils import timezone
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.menu import MenuItem
from wagtail.admin.panels import FieldPanel, HelpPanel, MultiFieldPanel, ObjectList
from wagtail.admin.ui.tables import Column, TitleColumn
from wagtail.snippets.views.snippets import CreateView, DeleteView, EditView, SnippetViewSet

from workspace.periods import KOLKATA

from . import event_text, events
from .models import Event, Post
from .staff import (
    CAPTION_LIMIT,
    TEXT_LIMIT,
    NextStepColumn,
    OnePermission,
    OpensItsPage,
    PlainIndexView,
    RunMenuItem,
    WithTargets,
    event_url,
    too_long,
)

Status = Event.Status
TOLD = ("title", "starts_at", "ends_at", "place", "link", "body")  # what the announcement shows


class EventForm(WithTargets):
    def clean(self) -> dict[str, Any]:
        cleaned: dict[str, Any] = super().clean()
        starts, ends = cleaned.get("starts_at"), cleaned.get("ends_at")
        if starts and starts <= timezone.now():
            self.add_error("starts_at", "This time has passed. Choose a later one.")
        elif starts and self.instance.announce_at and starts <= self.instance.announce_at:
            self.add_error(
                "starts_at",
                "It is announced only after that. Choose a later time, or take the announcement "
                "back first.",
            )
        if starts and ends and ends <= starts:
            self.add_error("ends_at", "It must end after it starts.")
        if not cleaned.get("place") and not cleaned.get("link") and "link" not in self.errors:
            self.add_error("place", "Say where it is, or give a web link below.")
        if cleaned.get("starts_at") and cleaned.get("title"):  # a refused time is not in it
            self._clean_length(cleaned)
        return cleaned

    def _clean_length(self, cleaned: dict[str, Any]) -> None:
        """The whole announcement counts, with the day, the time and the place."""
        told = {name: cleaned.get(name) or getattr(Event(), name) for name in TOLD}
        language = cleaned.get("language") or self.instance.language
        length = event_text.text(Event(**told, language=language), Post.Part.ANNOUNCEMENT).length
        picture = cleaned.get("image") if "image" in self.fields else self.instance.image
        limit = CAPTION_LIMIT if picture else TEXT_LIMIT
        if length > limit:
            self.add_error("body", too_long(length, limit))


WHAT = [FieldPanel("title"), FieldPanel("starts_at"), FieldPanel("ends_at")]
WHERE = [FieldPanel("place"), FieldPanel("link")]
REMIND = MultiFieldPanel(
    [FieldPanel("remind_1d"), FieldPanel("remind_1h"), FieldPanel("tell_people")],
    heading="Reminders",
    help_text="The bot sends them to the same chats by itself.",
)
WRITE = ObjectList(
    [
        HelpPanel(
            "<p>Saving sends nothing. Press “Save and go to announcing” at the bottom: the next "
            "page shows the event as Telegram will, with the buttons to send it to you only, to "
            "announce it now or to choose a time. People answer with Going, Maybe or Can't.</p>",
            heading="How it works",
        ),
        *WHAT,
        *WHERE,
        FieldPanel("body"),
        FieldPanel("image"),
        FieldPanel("targets"),
        FieldPanel("language"),
        REMIND,
    ],
    base_form_class=EventForm,
)


def _correction() -> Any:
    return ObjectList(
        [*WHAT, *WHERE, FieldPanel("body"), REMIND], base_form_class=EventForm
    ).bind_to_model(Event)


def _told(event: Event) -> tuple[str, str]:
    return event_text.text(event, Post.Part.ANNOUNCEMENT).html, event.link


class EventCreateView(OpensItsPage, CreateView):
    page_url = staticmethod(event_url)
    success_message = (
        "Saved as a draft. Nothing was sent yet: choose below. You find this event again under "
        "Telegram → Events."
    )

    def save_instance(self) -> Any:
        self.form.instance.author = self.request.user
        return super().save_instance()


class EventEditView(OpensItsPage, EditView):
    page_url = staticmethod(event_url)
    success_message = "Saved."

    def get_page_subtitle(self) -> str:
        return str(self.object.title)

    def get_panel(self) -> Any:
        return super().get_panel() if self.object.is_open else _correction()

    def get_form_class(self) -> Any:
        return self.panel.get_form_class()  # the viewset's own form always has every field

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        event = self.object
        if not (event.is_open or event.is_coming) or events.busy(event):
            messages.warning(
                request, events.BUSY if event.is_coming else "This event can't be changed now."
            )
            return redirect(event_url(event))
        response: HttpResponseBase = super().dispatch(request, *args, **kwargs)
        return response

    def form_valid(self, form: Any) -> Any:
        """It may have been announced, or cancelled, while this form was open: saving the old row
        over it would lose that."""
        with transaction.atomic():
            now = Event.objects.select_for_update().get(pk=self.object.pk)
            if now.status != form.instance.status or events.busy(now):
                messages.error(
                    self.request, "This event went out while you were writing. Nothing was saved."
                )
                return redirect(event_url(now))
            # answers are counted while a form is open
            form.instance.going, form.instance.maybe, form.instance.not_going = now.numbers
            # the words decide: the editor sends a text back a little different each time
            correct = now.status == Status.ANNOUNCED and _told(now) != _told(form.instance)
            if correct:
                self.success_message = (
                    "Saved. It is being corrected in every chat. To tell people about it, press "
                    "“Tell everybody about the change” below."
                )
            response = super().form_valid(form)
            if correct:
                events.corrected(Event.objects.get(pk=now.pk))
        return response


def keeps(event: Event) -> bool:
    """Announced and not over: it must be cancelled, or deleted from the chats, first."""
    return bool(event.status == Status.ANNOUNCED and not event.is_over)


class EventDeleteView(DeleteView):
    def get_page_subtitle(self) -> str:
        return str(self.object.title)

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        if not self.user_has_permission_for_instance("delete", self.object):
            messages.warning(request, "Cancel it, or delete it everywhere, first.")
            return redirect(event_url(self.object))
        response: HttpResponseBase = super().dispatch(request, *args, **kwargs)
        return response


class EventFilterSet(WagtailFilterSet):
    show = django_filters.ChoiceFilter(
        label="Show",
        method="filter_show",
        empty_label="All events",
        choices=[
            ("coming", "Coming"),
            ("drafts", "Not announced yet"),
            ("over", "Over"),
            ("cancelled", "Cancelled"),
        ],
    )

    class Meta:
        model = Event
        fields: list[str] = []

    def filter_show(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        now = timezone.now()
        over = Q(ends_at__lte=now) | Q(ends_at=None, starts_at__lte=now)
        if value == "drafts":
            return queryset.filter(status__in=(Status.DRAFT, Status.SCHEDULED))
        if value == "cancelled":
            return queryset.filter(status=Status.CANCELLED)
        announced = queryset.filter(status=Status.ANNOUNCED)
        return announced.filter(over) if value == "over" else announced.exclude(over)


def next_step(event: Event) -> str:
    return {
        Status.DRAFT: "Announce or schedule",
        Status.SCHEDULED: "Change or stop",
        Status.ANNOUNCED: "See answers",
    }.get(Status(event.status), "Open")


def day(event: Event) -> str:
    return f"{event.starts_at.astimezone(KOLKATA):%d %b %Y, %H:%M}"


class EventViewSet(SnippetViewSet):
    model = Event
    icon = "date"
    menu_label = "Events"
    menu_name = "telegram-events"
    menu_order = 293
    add_to_admin_menu = True
    index_view_class = PlainIndexView
    index_template_name = "wagtailadmin/generic/index.html"
    add_view_class = EventCreateView
    edit_view_class = EventEditView
    delete_view_class = EventDeleteView
    filterset_class = EventFilterSet
    search_fields = ["title", "place"]
    search_backend_name = None
    copy_view_enabled = False
    inspect_view_enabled = False
    list_per_page = 50
    ordering = ["-starts_at"]
    edit_handler = WRITE
    list_display = [
        TitleColumn("title", label="Event", get_url=event_url),
        NextStepColumn(
            next_step, event_url, lambda event: event.title, lambda e: e.status == Status.DRAFT
        ),
        Column("starts", label="When", accessor=day),
        Column("state", label="Status", accessor=lambda event: event.state),
        Column("going", label="Going"),
        Column("maybe", label="Maybe"),
        Column("not_going", label="Can't"),
    ]

    @property
    def permission_policy(self) -> OnePermission:
        return OnePermission(self.model, keeps=keeps)

    @property
    def menu_item_class(self) -> type[MenuItem]:
        return RunMenuItem
