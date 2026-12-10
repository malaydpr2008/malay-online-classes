"""Looking up accounts in the workspace (US5): account facts only, read-only.

A Learner's progress, bookmarks and likes are private to them (slice 005 FR-027: staff see
totals only), so nothing here reads them per person: "last active" is the last sign-in.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.contrib.auth import get_user_model
from django.db.models import F, Q, QuerySet

PAGE = 50
METHODS = {"google": "Google", "facebook": "Facebook"}


@dataclass(frozen=True)
class Facts:
    user: Any
    methods: list[str]
    roles: list[str]
    last_active: datetime | None
    comments: int
    suggestions: int
    two_factor: bool


def search(
    query: str = "",
    role: str = "",
    phone: str = "",
    answers: dict[str, str] | None = None,
    texts: dict[str, str] | None = None,
    verified: str = "",
    telegram: str = "",
) -> QuerySet[Any]:
    """Accounts, newest first. Deleted accounts no longer exist, so they can't be found.

    `phone` is `given` or `missing`; `answers` and `texts` are the profile filters of
    `profiles.selectors.matching` (slice 019 contracts/workspace.md); `verified` and `telegram`
    are keys of `learner_profiles.VERIFIED` and `TELEGRAM` (slice 020 US4)."""
    from profiles.selectors import matching

    users = get_user_model().objects.all()
    if phone == "given":
        users = users.exclude(phone="")
    elif phone == "missing":
        users = users.filter(phone="")
    proven = ~Q(phone="") & Q(phone=F("verified_phone"))
    if verified:
        users = users.filter(proven if verified == "yes" else ~proven)
    if telegram == "missing":
        users = users.filter(telegram__isnull=True)
    elif telegram == "blocked":
        users = users.filter(telegram__blocked_at__isnull=False)
    elif telegram in {"connected", "off"}:
        users = users.filter(
            telegram__isnull=False,
            telegram__blocked_at__isnull=True,
            telegram__updates_off_at__isnull=telegram == "connected",
        )
    if answers or texts:
        users = matching(users, answers or {}, texts or {})
    query = query.strip()
    if query:
        users = users.filter(Q(email__icontains=query) | Q(full_name__icontains=query))
    if role == "learners":
        users = users.filter(is_staff=False)
    elif role == "staff":
        users = users.filter(is_staff=True)
    return users.order_by("-date_joined", "-pk")


def methods_of(users: list[Any]) -> dict[int, list[str]]:
    """User id → sign-in methods, in one query for a page of users."""
    from allauth.socialaccount.models import SocialAccount

    found: dict[int, list[str]] = {user.pk: [] for user in users}
    for user in users:
        if user.has_usable_password():
            found[user.pk].append("Email")
    accounts = SocialAccount.objects.filter(user_id__in=list(found)).values_list(
        "user_id", "provider"
    )
    for user_id, provider in accounts:
        found[user_id].append(METHODS.get(provider, provider.capitalize()))
    return found


def facts(user_id: int) -> Facts | None:
    from allauth.mfa.models import Authenticator

    from engagement.models import Comment
    from qa.models import QuestionSuggestion

    user = search().select_related("telegram").filter(pk=user_id).first()
    if user is None:
        return None
    return Facts(
        user=user,
        methods=methods_of([user])[user.pk],
        roles=sorted(user.groups.values_list("name", flat=True)),
        last_active=user.last_login,
        comments=Comment.objects.filter(author=user).count(),
        suggestions=QuestionSuggestion.objects.filter(user=user).count(),
        two_factor=Authenticator.objects.filter(user=user, type=Authenticator.Type.TOTP).exists(),
    )
