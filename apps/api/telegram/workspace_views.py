"""Telegram → Chats, Join requests and one post's page (slice 021, contracts/workspace.md).

Every action is a POST that ends in a redirect with one message. Staff actions on chats and people
ask Telegram at once, so its answer is what they read.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any, cast

from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponseBase, QueryDict
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe

from accounts.models import User
from profiles import selectors
from workspace.periods import KOLKATA
from workspace.views import WorkspacePage

from . import access, chats, client, joining, markup, members, posts, reasons
from .messages import to_member
from .models import (
    RUN_TELEGRAM,
    Chat,
    Delivery,
    JoinRequest,
    Membership,
    Post,
    TelegramAccount,
)

PEOPLE_SHOWN = 100
LOOKS = 5  # a deletion takes a second or two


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
            write_url=reverse(getattr(Post, "snippet_viewset").get_url_name("add")),  # noqa: B009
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
        chosen = chat.audience.get("answers") or {}
        people = chat.memberships.select_related("user").exclude(state=Membership.State.LEFT)
        context.update(
            chat=chat,
            missing=chats.missing_rights(chat),
            questions=[
                {
                    "key": question.key,
                    "label": question.label("en"),
                    "open": bool(chosen.get(question.key)),
                    "choices": [
                        (choice.key, choice.label, choice.key in chosen.get(question.key, []))
                        for choice in selectors.choices_for(question, "en")
                    ],
                }
                for question in selectors.questions()
                if question.has_choices
            ],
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
    answers = {}
    for question in selectors.questions():
        if question.has_choices:
            known = {choice.key for choice in selectors.choices_for(question, "en")}
            wanted = [key for key in data.getlist(f"a_{question.key}") if key in known]
            if wanted:
                answers[question.key] = wanted
    chat.audience = {"answers": answers, "verified": data.get("verified") == "1"}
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


# ── One post ─────────────────────────────────────────────────────────────────────────────────


class PostPage(TelegramPage):
    template_name = "telegram/post.html"
    page_title = "Telegram post"

    @property
    def post_shown(self) -> Post:
        if not hasattr(self, "_post"):
            self._post = get_object_or_404(Post, pk=self.kwargs["pk"])
        return self._post

    def _list_url(self) -> str:
        viewset: Any = getattr(Post, "snippet_viewset")  # noqa: B009
        return reverse(viewset.get_url_name("list"))

    def crumbs(self) -> list[tuple[str, str]]:
        return [("Telegram posts", self._list_url()), (self.page_title, "")]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        post = self.post_shown
        viewset: Any = getattr(Post, "snippet_viewset")  # noqa: B009
        states = set(post.deliveries.values_list("status", flat=True))
        context.update(
            post=post,
            # built by `markup` from escaped text and Telegram's few tags only
            body=mark_safe(markup.convert(post.body).html),  # noqa: S308
            photos=[photo.image for photo in post.photos.all() if photo.image],
            buttons=post.buttons.all(),
            targets=posts.targets_of(post) if post.is_open else [],
            rows=post.deliveries.select_related("chat", "topic"),
            edit_url=reverse(viewset.get_url_name("edit"), args=[post.pk]),
            sending=post.status == Post.Status.SENDING,
            changeable=post.is_open or post.is_out or post.status == Post.Status.FAILED,
            failed=Delivery.Status.FAILED in states,
            unsure=Delivery.Status.UNKNOWN in states,
            pinned=post.deliveries.filter(pinned=True).exists(),
            wait=self._wait() if post.status != Post.Status.DELETED else 0,
            list_url=self._list_url(),
            add_url=reverse(viewset.get_url_name("add")),
            # a post that is in the chats leaves them first
            remove_url=None
            if post.is_out or post.status == Post.Status.SENDING
            else reverse(viewset.get_url_name("delete"), args=[post.pk]),
        )
        return context

    def _wait(self) -> int:
        """How many more times the page looks again by itself, after "Delete it everywhere"."""
        typed = self.request.GET.get("wait", "")
        return min(int(typed), LOOKS) if typed.isdecimal() else 0

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        post, action = self.post_shown, request.POST.get("action", "")
        try:
            said = self._do(post, action, request.POST)
        except posts.NotNow as error:
            messages.error(request, str(error))
        else:
            messages.success(request, said)
            if action == "delete":
                return redirect(f"{reverse('telegram:post', args=[post.pk])}?wait={LOOKS}")
        return redirect("telegram:post", pk=post.pk)

    def _do(self, post: Post, action: str, data: QueryDict) -> str:
        if action == "to_me":
            posts.show_me(post, self.staff)
            return "Sent to you only. Look in Telegram."
        if action == "send":
            posts.send(post)
            return "On its way. The results appear below."
        if action == "schedule":
            posts.schedule(post, _when(data.get("when", "")))
            return "Scheduled. You can still change it or take it back."
        if action == "unschedule":
            posts.unschedule(post)
            return "Back to a draft. It won't be sent."
        if action in ("retry", "retry_unsure"):
            posts.retry(post, unsure=action == "retry_unsure")
            return "Trying those chats again."
        if action == "seen":
            posts.seen(post)
            return "Taken off “Needs your attention”."
        if action == "delete":
            posts.change(post, action)
            return "It is being deleted from every chat. This page shows when it is done."
        if action in ("pin", "unpin"):
            posts.change(post, action)
            return "On its way to every chat. Reload the page to see the results."
        raise Http404


def _when(typed: str) -> datetime:
    """`datetime-local` gives India time without saying so."""
    try:
        return timezone.make_aware(datetime.fromisoformat(typed), KOLKATA)
    except ValueError:
        raise posts.NotNow("Choose the day and time first.") from None
