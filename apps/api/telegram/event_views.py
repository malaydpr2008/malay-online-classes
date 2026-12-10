"""One event's page (slice 022 US1, contracts/workspace.md): how it looks, announcing it, the
answers, the reminders and what was sent."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.db import transaction
from django.db.models import Count
from django.http import Http404, HttpRequest, HttpResponseBase, QueryDict
from django.shortcuts import get_object_or_404, redirect
from django.utils.safestring import mark_safe

from . import event_text, events, posts
from .models import Delivery, Event, MemberDelivery, Post
from .staff import event_url, snippet_url
from .workspace_views import TelegramPage, looks_again, send_words, when_typed

Status = Event.Status


def _what_was_sent(event: Event) -> list[dict[str, Any]]:
    """Each announcement, reminder and notice: how many have it, and why the others don't."""
    found = []
    for post in event.posts.order_by("pk"):
        if post.for_members:
            got, total = post.counts.get("sent", 0), sum(post.counts.values())
            result = f"{got} {'person' if got == 1 else 'people'}"
            problems = list(
                post.member_deliveries.filter(
                    status__in=(MemberDelivery.Status.FAILED, MemberDelivery.Status.UNKNOWN)
                )
                .order_by()
                .values_list("error")
                .annotate(number=Count("pk"))
            )
            problems = [(f"{number} people", error) for error, number in problems]
        else:
            rows = list(post.deliveries.select_related("chat", "topic"))
            got, total = sum(row.status == Delivery.Status.SENT for row in rows), len(rows)
            result = f"{got} of {total} chat{'' if total == 1 else 's'}"
            problems = [
                (posts.Target(row.chat, row.topic).label, row.error or f"Last change: {row.note}")
                for row in rows
                if row.error or row.note
            ]
        found.append(
            {
                "post": post,
                "to": "People" if post.for_members else "Chats",
                "result": result,
                "problems": problems,
                "failed": post.status in (Post.Status.FAILED, Post.Status.PARTLY_FAILED),
                "unsure": (post.member_deliveries if post.for_members else post.deliveries)
                .filter(status="unknown")
                .exists(),
            }
        )
    return found


class EventPage(TelegramPage):
    template_name = "telegram/event.html"
    header_icon = "date"

    @property
    def event(self) -> Event:
        if not hasattr(self, "_event"):
            self._event = get_object_or_404(Event, pk=self.kwargs["pk"])
        return self._event

    def get_page_title(self) -> str:
        return self.event.title

    def crumbs(self) -> list[tuple[str, str]]:
        return [("Telegram events", snippet_url(Event, "list")), (self.event.title, "")]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        event = self.event
        part = Post.Part.ANNOUNCEMENT
        rows = (event_text.keyboard(event, part) or {}).get("inline_keyboard", [])
        sent = _what_was_sent(event)
        sending = any(row["post"].status == Post.Status.SENDING for row in sent)
        deleted = event.status == Status.DELETED
        targets = events.targets_of(event) if event.is_open and not event.has_started else []
        context.update(
            event=event,
            # built by `event_text` from escaped text and Telegram's few tags only
            body=mark_safe(event_text.text(event, part).html),  # noqa: S308
            pictures=[event.image] if event.image else [],
            taps=[button["text"] for row in rows for button in row if "url" not in button],
            buttons=[
                {"label": button["text"], "url": ""}
                for row in rows
                for button in row
                if "url" in button
            ],
            targets=events.targets_of(event) if event.is_open else [],
            send_words=send_words("Announce", len(targets), "chat", "chats"),
            reminders=events.reminders(event),
            answered=events.answered(event) if not event.is_open else [],
            sent=sent,
            sending=sending,
            wait=looks_again(self.request) if not deleted or events.left_in_chats(event) else 0,
            changeable=event.is_open or (event.is_coming and not sending),
            left=deleted and events.left_in_chats(event),
            list_url=snippet_url(Event, "list"),
            add_url=snippet_url(Event, "add"),
            edit_url=snippet_url(Event, "edit", event.pk),
            remove_url=None
            if event.status == Status.ANNOUNCED and not event.is_over
            else snippet_url(Event, "delete", event.pk),
        )
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        event, action = self.event, request.POST.get("action", "")
        try:
            with transaction.atomic():
                said = self._do(event, action, request.POST)
        except posts.NotNow as error:
            messages.error(request, str(error))
        else:
            messages.success(request, said)
            if action in ("delete", "cancel"):
                return redirect(f"{event_url(event)}?wait=5")
        return redirect(event_url(event))

    def _do(self, event: Event, action: str, data: QueryDict) -> str:
        if action == "to_me":
            events.show_me(event, self.staff)
            return "Sent to you only. Look in Telegram."
        if action == "announce":
            events.announce(event)
            return "On its way. The answers and results appear below."
        if action == "schedule":
            events.schedule(event, when_typed(data.get("when", "")))
            return "Scheduled. You can still change it or take it back."
        if action == "unschedule":
            events.unschedule(event)
            return "Back to a draft. It won't be announced."
        if action == "notice":
            events.notice(event)
            return "Everybody is being told about the change."
        if action == "cancel":
            events.cancel(event, tell=data.get("tell") == "1")
            return "Cancelled. The announcement says so in every chat, and no reminder goes out."
        if action == "delete":
            events.delete(event)
            return "It is being deleted from every chat."
        if action in ("retry", "retry_unsure", "seen"):
            post = get_object_or_404(event.posts, pk=data.get("post") or 0)
            if action == "seen":
                posts.seen(post)
                return "Taken off “Needs your attention”."
            posts.retry(post, unsure=action == "retry_unsure")
            return "Trying again."
        raise Http404
