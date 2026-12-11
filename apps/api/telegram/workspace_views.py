"""Telegram → Chats, Join requests, Messages to members and one post's page (slices 021 and 022,
contracts/workspace.md). An event's page is in `event_views.py`.

Every action is a POST that ends in a redirect with one message. Staff actions on chats and people
ask Telegram at once, so its answer is what they read.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any, cast

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseBase, QueryDict
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe

from accounts.models import User
from workspace.periods import KOLKATA
from workspace.views import WorkspacePage

from . import (
    access,
    audience,
    auto,
    chats,
    client,
    delivery,
    joining,
    member_delivery,
    members,
    posts,
    reasons,
)
from .messages import to_member
from .models import (
    RUN_TELEGRAM,
    Chat,
    Delivery,
    JoinRequest,
    MemberDelivery,
    Membership,
    Post,
    SavedText,
    Source,
    TelegramAccount,
)
from .post_admin import next_step, summary
from .staff import list_url, post_url, snippet_url, write_url

PEOPLE_SHOWN = 100
LOOKS = 5  # a deletion takes a second or two
MESSAGES_A_PAGE = 25


class TelegramPage(WorkspacePage):
    """Behind `run_telegram`; nothing is here without a bot (FR-002)."""

    permission = RUN_TELEGRAM
    header_icon = "mail"
    http_method_names = ["get", "head", "options", "post"]

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        if not access.configured():
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    @property
    def staff(self) -> User:
        return cast(User, self.request.user)


def _name(user: User) -> str:
    return user.full_name or user.email


# ── Chats ────────────────────────────────────────────────────────────────────────────────────


class ChatsPage(TelegramPage):
    template_name = "telegram/chats.html"
    page_title = "Telegram chats"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        found = Chat.objects.order_by("removed_at", "title")
        context.update(
            rows=[
                {
                    "chat": chat,
                    "audience": joining.audience_words(chat),
                    "missing": len(chats.missing_rights(chat)),
                }
                for chat in found
            ],
            connected=TelegramAccount.objects.filter(user=self.staff).exists(),
            add=chats.add_links(),
            write_url=write_url(),
            connect_url="/me/telegram",
        )
        return context


class ChatPage(TelegramPage):
    template_name = "telegram/chat.html"

    @property
    def chat(self) -> Chat:
        if not hasattr(self, "_chat"):
            self._chat = get_object_or_404(Chat, pk=self.kwargs["pk"])
        return self._chat

    def get_page_title(self) -> str:
        return self.chat.title

    def crumbs(self) -> list[tuple[str, str]]:
        return [("Telegram chats", reverse("telegram:chats")), (self.chat.title, "")]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        chat = self.chat
        people = chat.memberships.select_related("user").exclude(state=Membership.State.LEFT)
        context.update(
            chat=chat,
            missing=chats.missing_rights(chat),
            questions=audience.questions(chat.audience),
            join_modes=Chat.JoinMode.choices,
            topics=chat.topics.all(),
            people=[(row, _name(row.user)) for row in people[:PEOPLE_SHOWN]],
            waiting=chat.join_requests.filter(state=JoinRequest.State.WAITING).count(),
            requests_url=reverse("telegram:requests"),
        )
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        chat, data = self.chat, request.POST
        if chat.removed_at is not None:
            messages.error(request, reasons.REMOVED)
            return redirect("telegram:chat", pk=chat.pk)
        actions: dict[str, Callable[[Chat, QueryDict], str]] = {
            "check": _check,
            "audience": _audience,
            "joining": _joining,
            "new_link": lambda chat, data: _joining(chat, data, mode=chat.join_mode),
            "topic": _topic,
            "leave": _leave,
            "person": _person,
        }
        action = actions.get(data.get("action", ""))
        if action is None:
            raise Http404
        try:
            messages.success(request, action(chat, data))
        except client.TelegramError as error:
            messages.error(request, reasons.plain(error))
        except posts.NotNow as error:
            messages.error(request, str(error))
        return redirect("telegram:chat", pk=chat.pk)


def _check(chat: Chat, data: QueryDict) -> str:
    if not chats.refresh(chat):
        raise posts.NotNow(reasons.UNREACHABLE)
    if chat.removed_at is not None:
        raise posts.NotNow(reasons.REMOVED)
    return "Checked with Telegram just now."


def _audience(chat: Chat, data: QueryDict) -> str:
    chat.audience = audience.read(data)
    chat.save(update_fields=["audience"])
    return f"Saved. For: {joining.audience_words(chat)}."


def _joining(chat: Chat, data: QueryDict, mode: str = "") -> str:
    mode = mode or data.get("mode", "")
    if mode not in Chat.JoinMode.values:
        raise Http404
    chats.set_joining(chat, mode)
    if mode == Chat.JoinMode.OFF:
        return "Saved. The old link no longer works."
    return "Saved. There is a new link; an older one no longer works."


def _topic(chat: Chat, data: QueryDict) -> str:
    name = data.get("name", "").strip()[:128]
    if not name:
        raise posts.NotNow("Write the topic's name.")
    chats.make_topic(chat, name)
    return f"Topic “{name}” is ready."


def _leave(chat: Chat, data: QueryDict) -> str:
    chats.leave(chat)
    return "The bot left the chat. Its links no longer work."


def _person(chat: Chat, data: QueryDict) -> str:
    row = get_object_or_404(chat.memberships.select_related("user", "chat"), pk=data.get("person"))
    name, what = _name(row.user), data.get("what", "")
    if what in members.MUTES:
        members.mute(row, members.MUTES[what])
        return f"{name} can read but not write for now."
    if what == "unmute":
        members.unmute(row)
        return f"{name} can write again."
    if what == "remove":
        members.remove(row)
        return f"{name} was removed and can't come back until you allow it."
    if what == "allow":
        members.allow_back(row)
        return f"{name} may join again with the link."
    raise Http404


# ── Join requests ────────────────────────────────────────────────────────────────────────────


class RequestsPage(TelegramPage):
    template_name = "telegram/requests.html"
    page_title = "Join requests"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        waiting = joining.waiting().select_related("chat", "user")[:PEOPLE_SHOWN]
        context["rows"] = [
            {
                "request": row,
                "name": _name(row.user),
                "audience": joining.audience_words(row.chat),
                "learner_url": reverse("workspace:learner", args=[row.user_id]),
            }
            for row in waiting
        ]
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        approve = request.POST.get("action") == "approve"
        rows = JoinRequest.objects.select_related("chat", "user")
        row = get_object_or_404(rows, pk=request.POST.get("request"))
        if row.state != JoinRequest.State.WAITING:
            messages.warning(request, "This request was already decided.")
            return redirect("telegram:requests")
        try:
            joining.decide(row, approve=approve, by=self.staff)
        except client.TelegramError as error:
            messages.error(request, reasons.plain(error))
            return redirect("telegram:requests")
        if row.state == JoinRequest.State.GONE:
            messages.warning(request, f"{_name(row.user)} took the request back.")
        elif approve:
            to_member(row.user, "join_approved", chat=row.chat.title)
            messages.success(request, f"{_name(row.user)} is in {row.chat.title}.")
        else:
            messages.success(request, f"{_name(row.user)} was declined.")
        return redirect("telegram:requests")


# ── Messages to members (slice 022) ──────────────────────────────────────────────────────────


class MessagesPage(TelegramPage):
    template_name = "telegram/messages.html"
    page_title = "Messages to members"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        found = Post.objects.filter(to=Post.To.MEMBERS, event=None).select_related("event")
        page = Paginator(found, MESSAGES_A_PAGE).get_page(self.request.GET.get("p"))
        context.update(
            page=page,
            rows=[
                {
                    "post": post,
                    "summary": summary(post),
                    "url": post_url(post),
                    "step": next_step(post),
                    "main": post.status == Post.Status.DRAFT,
                    "who": audience.words(post.audience),
                    "got": None if post.is_open else post.counts.get("sent", 0),
                }
                for post in page
            ],
            add_url=write_url(members=True),
        )
        return context


# ── One post, or one message to members ──────────────────────────────────────────────────────


def looks_again(request: HttpRequest) -> int:
    """How many more times the page looks again by itself, after "Delete it everywhere"."""
    typed = request.GET.get("wait", "")
    return min(int(typed), LOOKS) if typed.isdecimal() else 0


def send_words(verb: str, number: int, one: str, many: str) -> str:
    """The main button; none when there is nobody to send to."""
    return f"{verb} it now to {number} {one if number == 1 else many}" if number else ""


WHY: dict[str, str] = {
    Source.COURSE: "a new course is on the website",
    Source.ARTICLE: "a new article is on the website",
    Source.QUESTION: "a new Answer is on the website",
    Source.LESSONS: "a course has new lessons",
}


class PostPage(TelegramPage):
    @property
    def post_shown(self) -> Post:
        if not hasattr(self, "_post"):
            self._post = get_object_or_404(
                Post.objects.select_related("event"), pk=self.kwargs["pk"]
            )
        return self._post

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        if self.post_shown.event_id:
            return redirect(post_url(self.post_shown))
        return super().get(request, *args, **kwargs)

    def get_template_names(self) -> list[str]:
        members = self.post_shown.for_members
        return ["telegram/message.html" if members else "telegram/post.html"]

    def get_page_title(self) -> str:
        return "Message to members" if self.post_shown.for_members else "Telegram post"

    def crumbs(self) -> list[tuple[str, str]]:
        post = self.post_shown
        name = "Messages to members" if post.for_members else "Telegram posts"
        return [(name, list_url(post)), (self.get_page_title(), "")]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        post = self.post_shown
        rows: Any = post.member_deliveries if post.for_members else post.deliveries
        states = set(rows.order_by().values_list("status", flat=True).distinct())
        context.update(
            post=post,
            # built by `markup` from escaped text and Telegram's few tags only
            body=mark_safe(delivery.body_of(post).html),  # noqa: S308
            pictures=[picture for picture in delivery.pictures(post) if picture],
            buttons=post.buttons.all(),
            edit_url=snippet_url(Post, "edit", post.pk),
            sending=post.status == Post.Status.SENDING,
            changeable=post.is_open or post.is_out or post.status == Post.Status.FAILED,
            failed=Delivery.Status.FAILED in states,
            unsure=Delivery.Status.UNKNOWN in states,
            wait=looks_again(self.request) if post.status != Post.Status.DELETED else 0,
            list_url=list_url(post),
            add_url=write_url(members=post.for_members),
            can_delete=posts.can_delete(post),
            has_text=bool(post.body),
            # a post that is in the chats leaves them first
            remove_url=None
            if posts.can_delete(post) or post.status == Post.Status.SENDING
            else snippet_url(Post, "delete", post.pk),
            **(self._members(post) if post.for_members else self._chats(post)),
        )
        return context

    def _chats(self, post: Post) -> dict[str, Any]:
        targets = posts.targets_of(post) if post.is_open else []
        return {
            "targets": targets,
            **(self._automatic(post) if post.source else {}),
            "send_words": send_words("Send", len(targets), "chat", "chats"),
            "rows": post.deliveries.select_related("chat", "topic"),
            "pinned": post.deliveries.filter(pinned=True).exists(),
        }

    def _automatic(self, post: Post) -> dict[str, Any]:
        """Slice 023: why the bot wrote it, and both languages with their share cards."""
        hindi = delivery.body_of(post, "hi") if post.body_hi else None
        button = post.buttons.first()
        return {
            "why": WHY[post.source],
            "page_url": button.url if button else "",
            "card": auto.card(post, "en"),
            "card_hi": auto.card(post, "hi") if hindi else None,
            "body_hi": mark_safe(hindi.html) if hindi else "",  # noqa: S308
        }

    def _members(self, post: Post) -> dict[str, Any]:
        rows = post.member_deliveries.order_by()
        counts = member_delivery.tally(post.pk) if rows.exists() else post.counts
        hindi = delivery.body_of(post, "hi") if post.body_hi else None
        waiting = counts.get("waiting", 0) + counts.get("sending", 0)
        numbers = audience.numbers(post) if post.is_open else None
        return {
            "who": audience.words(post.audience),
            "numbers": numbers,
            "send_words": send_words("Send", numbers.get if numbers else 0, "person", "people"),
            "this_week": posts.this_week() if post.is_open else 0,
            "many": posts.MANY_A_WEEK,
            "body_hi": mark_safe(hindi.html) if hindi else "",  # noqa: S308
            "results": [
                (value, label, counts[value])
                for value, label in MemberDelivery.Status.choices
                if counts.get(value)
            ],
            "got": counts.get("sent", 0),
            "total": sum(counts.values()),
            "done": sum(counts.values()) - waiting,
            "problems": rows.exclude(error="").values_list("error").annotate(Count("pk")),
            "refused": rows.exclude(note="").values_list("note").annotate(Count("pk")),
        }

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        post, action = self.post_shown, request.POST.get("action", "")
        if post.event_id:
            raise Http404
        try:
            said = self._do(post, action, request.POST)
        except posts.NotNow as error:
            messages.error(request, str(error))
        else:
            messages.success(request, said)
            if action == "delete":
                return redirect(f"{post_url(post)}?wait={LOOKS}")
        return redirect(post_url(post))

    def _do(self, post: Post, action: str, data: QueryDict) -> str:
        if action == "to_me":
            posts.show_me(post, self.staff)
            return "Sent to you only. Look in Telegram."
        if action == "send":
            posts.send(post)
            return "On its way. The results appear below."
        if action == "schedule":
            posts.schedule(post, when_typed(data.get("when", "")))
            return "Scheduled. You can still change it or take it back."
        if action == "unschedule":
            posts.unschedule(post)
            return "Back to a draft. It won't be sent."
        if action == "stop":
            posts.stop(post)
            return "Stopped. Nobody further gets it."
        if action in ("retry", "retry_unsure"):
            posts.retry(post, unsure=action == "retry_unsure")
            return "Trying again." if post.for_members else "Trying those chats again."
        if action == "seen":
            posts.seen(post)
            return "Taken off “Needs your attention”."
        if action == "save_text":
            return _save_text(post, data.get("name", "").strip())
        if action == "delete":
            posts.change(post, action)
            return "It is being deleted from every chat. This page shows when it is done."
        if action in ("pin", "unpin"):
            posts.change(post, action)
            return "On its way to every chat. Reload the page to see the results."
        raise Http404


def _save_text(post: Post, name: str) -> str:
    """A post worth keeping (022 US3)."""
    if not name:
        raise posts.NotNow("Give the text a name first.")
    if len(name) > 80:
        raise posts.NotNow("The name can have up to 80 characters.")
    if not post.body:
        raise posts.NotNow("This post has no text.")
    defaults = {"body": post.body, "body_hi": post.body_hi}
    _, created = SavedText.objects.get_or_create(name=name, defaults=defaults)
    if not created:
        raise posts.NotNow("There is already a saved text with this name. Choose another.")
    return f"Saved as “{name}”. You find it under Telegram → Saved texts."


def when_typed(typed: str) -> datetime:
    """`datetime-local` gives India time without saying so."""
    try:
        return timezone.make_aware(datetime.fromisoformat(typed), KOLKATA)
    except ValueError:
        raise posts.NotNow("Choose the day and time first.") from None
