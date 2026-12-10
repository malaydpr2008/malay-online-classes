"""Who a chat or a message is for (slice 021 US3, slice 022 US2).

One small JSON says it: `{"answers": {question key: [choice keys]}, "verified": bool}`, for a
message also `{"chats": [chat pk]}`. Any of the answers within a question, every question, the
phone if asked, any of the chats. `joining.matches` asks this about one person; `accounts_for` asks
the database about everybody (`tests/test_audience.py` keeps the two in step).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db.models import Count, Exists, F, OuterRef, Q, QuerySet
from django.http import QueryDict

from accounts.models import User
from profiles import selectors

from .models import Chat, EventAnswer, Membership, Post, TelegramAccount

EVERYONE = "Every connected member"
CAN_GET_IT = Q(updates_off_at=None, blocked_at=None)


# ── The form ─────────────────────────────────────────────────────────────────────────────────


def questions(audience: dict[str, Any]) -> list[dict[str, Any]]:
    """The profile questions with choices, as `_audience.html` draws them."""
    chosen = audience.get("answers") or {}
    return [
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
    ]


def read(data: QueryDict) -> dict[str, Any]:
    """What staff ticked; unknown answers are dropped."""
    answers = {}
    for question in selectors.questions():
        if question.has_choices:
            known = {choice.key for choice in selectors.choices_for(question, "en")}
            wanted = [key for key in data.getlist(f"a_{question.key}") if key in known]
            if wanted:
                answers[question.key] = wanted
    return {"answers": answers, "verified": data.get("verified") == "1"}


def read_chats(data: QueryDict) -> list[int]:
    wanted = {int(pk) for pk in data.getlist("in_chat") if pk.isdecimal()}
    return list(Chat.objects.filter(pk__in=wanted).values_list("pk", flat=True))


def words(audience: dict[str, Any]) -> str:
    """ "Class: 9, 10 · phone verified", or everyone connected."""
    chosen = audience.get("answers") or {}
    parts = []
    for question in selectors.questions(include_archived=True) if chosen else []:
        if question.key in chosen:
            labels = {
                choice.key: choice.label
                for choice in selectors.choices_for(question, "en", include_archived=True)
            }
            names = ", ".join(labels.get(key, key) for key in chosen[question.key])
            parts.append(f"{question.label('en')}: {names}")
    if audience.get("verified"):
        parts.append("phone verified")
    if pks := audience.get("chats"):
        titles = list(Chat.objects.filter(pk__in=pks).values_list("title", flat=True))
        parts.append(f"in {', '.join(titles) or 'a chat that is gone'}")
    return " · ".join(parts) or EVERYONE


# ── The people ───────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Numbers:
    get: int
    off: int  # turned messages off
    blocked: int  # blocked the bot

    @property
    def wont(self) -> int:
        return self.off + self.blocked


def accounts_for(post: Post) -> QuerySet[TelegramAccount]:
    """Everybody the message is for, with those who match but can't get it."""
    if post.event_id:  # its reminder or notice: who said Going or Maybe
        coming = (EventAnswer.Answer.GOING, EventAnswer.Answer.MAYBE)
        people = EventAnswer.objects.filter(
            event_id=post.event_id, answer__in=coming, user__isnull=False
        )
        return TelegramAccount.objects.filter(
            user__is_active=True, user_id__in=people.values("user_id")
        )
    wanted = post.audience
    users = selectors.any_of(User.objects.filter(is_active=True), wanted.get("answers") or {})
    if wanted.get("verified"):
        users = users.exclude(phone="").filter(verified_phone=F("phone"))
    if pks := wanted.get("chats"):
        inside = Membership.objects.filter(
            user=OuterRef("pk"), chat_id__in=pks, state=Membership.State.IN
        )
        users = users.filter(Exists(inside))
    return TelegramAccount.objects.filter(user__in=users)


def receivers(post: Post) -> QuerySet[TelegramAccount]:
    return accounts_for(post).filter(CAN_GET_IT)


def numbers(post: Post) -> Numbers:
    found = accounts_for(post).aggregate(
        get=Count("pk", filter=CAN_GET_IT),
        off=Count("pk", filter=Q(updates_off_at__isnull=False, blocked_at=None)),
        blocked=Count("pk", filter=Q(blocked_at__isnull=False)),
    )
    return Numbers(**found)
