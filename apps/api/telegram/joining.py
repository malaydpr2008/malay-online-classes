"""Who gets into a chat (slice 021 US3, research R3, R4).

One link per chat; the bot checks the person who asks. A connected member the chat is for gets in, a
stranger is turned away without a trace, any other member waits for staff.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from accounts.models import User
from profiles import selectors

from . import client
from .models import Chat, HandledUpdate, JoinRequest, Membership, TelegramAccount

Kind = HandledUpdate.Kind
Outcome = HandledUpdate.Outcome
State = JoinRequest.State


@dataclass(frozen=True)
class Viewer:
    """What an audience is compared with, read once for many chats."""

    answers: dict[str, Any]
    verified: bool

    @classmethod
    def of(cls, user: User) -> Viewer:
        return cls(selectors.visible_answers(user), user.phone_verified)


def matches(chat: Chat, viewer: Viewer) -> bool:
    """Any of the chosen answers within a question, every question, and the phone if asked."""
    if chat.audience.get("verified") and not viewer.verified:
        return False
    for key, wanted in (chat.audience.get("answers") or {}).items():
        given = viewer.answers.get(key)
        if not isinstance(given, list) or not set(given) & set(wanted):
            return False
    return True


def audience_words(chat: Chat) -> str:
    """ "Class: 9, 10 · phone verified", or everyone connected."""
    chosen = chat.audience.get("answers") or {}
    parts = []
    for question in selectors.questions(include_archived=True):
        if question.key in chosen:
            labels = {
                choice.key: choice.label
                for choice in selectors.choices_for(question, "en", include_archived=True)
            }
            names = ", ".join(labels.get(key, key) for key in chosen[question.key])
            parts.append(f"{question.label('en')}: {names}")
    if chat.audience.get("verified"):
        parts.append("phone verified")
    return " · ".join(parts) or "Every connected member"


@dataclass(frozen=True)
class GroupForMember:
    chat: Chat
    state: str  # none · waiting · in


def groups_for(user: User) -> list[GroupForMember]:
    """The chats this member may join or is in, by title (FR-012)."""
    if not TelegramAccount.objects.filter(user=user).exists():
        return []
    open_chats = Chat.objects.in_use().exclude(join_mode=Chat.JoinMode.OFF).exclude(invite_link="")
    viewer = Viewer.of(user)
    states = dict(Membership.objects.filter(user=user).values_list("chat_id", "state"))
    waiting = set(
        JoinRequest.objects.filter(user=user, state=State.WAITING).values_list("chat_id", flat=True)
    )
    found = []
    for chat in open_chats:
        state = states.get(chat.pk)
        if state == Membership.State.REMOVED or not matches(chat, viewer):
            continue
        if state == Membership.State.IN:
            found.append(GroupForMember(chat, "in"))
        else:
            found.append(GroupForMember(chat, "waiting" if chat.pk in waiting else "none"))
    return found


def asked(request: dict[str, Any]) -> tuple[str, str, JoinRequest | None]:
    """`chat_join_request`: the update's kind and outcome, and the request staff or the bot
    decide. The caller turns a stranger away."""
    chat = Chat.objects.in_use().filter(tg_chat_id=request["chat"]["id"]).first()
    if chat is None or chat.join_mode != Chat.JoinMode.APPROVAL:
        return Kind.IGNORED, Outcome.OK, None
    account = (
        TelegramAccount.objects.select_related("user")
        .filter(tg_user_id=request["from"]["id"])
        .first()
    )
    if account is None or not account.user.is_active:
        return Kind.JOIN_REQUEST, Outcome.DECLINED, None
    row, _ = JoinRequest.objects.get_or_create(
        chat=chat, user=account.user, state=State.WAITING, defaults={}
    )
    fits = matches(chat, Viewer.of(account.user))
    return Kind.JOIN_REQUEST, Outcome.APPROVED if fits else Outcome.WAITING, row


def decide(row: JoinRequest, *, approve: bool, by: User | None = None) -> JoinRequest:
    """Tells Telegram, then records it. May raise TelegramError: the request then still waits.
    A request the person took back becomes `gone`."""
    account = TelegramAccount.objects.filter(user=row.user).first()
    if row.state != State.WAITING:
        return row
    state = State.APPROVED if approve else State.DECLINED
    if account is None:
        state = State.GONE
    else:
        try:
            client.call(
                "approveChatJoinRequest" if approve else "declineChatJoinRequest",
                chat_id=row.chat.tg_chat_id,
                user_id=account.tg_user_id,
            )
        except client.Refused as error:
            said = error.reason.lower()
            if "hide_requester_missing" not in said and "already_participant" not in said:
                raise
            state = State.GONE
    with transaction.atomic():
        row.state, row.decided_by, row.decided_at = state, by, timezone.now()
        row.save(update_fields=["state", "decided_by", "decided_at"])
        if state == State.APPROVED:
            came_in(row.chat, row.user)
    return row


def waiting() -> QuerySet[JoinRequest]:
    """What staff have to decide: the bot lets in those the chat is for within seconds."""
    return JoinRequest.objects.filter(state=State.WAITING, chat__removed_at=None)


def came_in(chat: Chat, user: User) -> None:
    now = timezone.now()
    Membership.objects.update_or_create(
        chat=chat,
        user=user,
        defaults={"state": Membership.State.IN, "joined_at": now, "changed_at": now},
    )
