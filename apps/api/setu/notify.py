"""Alerts (FR-005): Telegram at once, and email for the few that matter. One wording for both."""

from __future__ import annotations

from django.conf import settings
from django.db import transaction
from django.urls import reverse

from accounts.models import User
from accounts.tasks import send_email
from telegram import messages, texts

from .models import Institute, Person, Role

ROLE_WORDS: dict[str, tuple[str, str]] = {
    Role.HEAD.value: ("Head", "प्रमुख"),
    Role.FRONT_DESK.value: ("Front desk", "फ़्रंट डेस्क"),
    Role.PAGE_MANAGER.value: ("Page manager", "पेज प्रबंधक"),
    Role.TEACHER.value: ("Teacher", "शिक्षक"),
}


def role_words(roles: list[str], language: str) -> str:
    return ", ".join(ROLE_WORDS[role][language == "hi"] for role in roles)


def _tell(user: User, key: str, *, email: bool = True, **params: str) -> None:
    messages.to_member(user, key, **params)
    if not email:
        return
    language = user.preferred_language
    subject = texts.text(f"{key}_subject", language, **params)
    body = texts.text(key, language, **params)
    transaction.on_commit(
        lambda: send_email.delay(
            subject=" ".join(subject.split()),
            body=f"{body}\n",
            to=[user.email],
            from_email=settings.DEFAULT_FROM_EMAIL,
        )
    )


def application(institute: Institute) -> None:
    """To the owner: every Super Admin."""
    url = f"{settings.SITE_URL}{reverse('setu:institute', args=[institute.pk])}"
    for owner in User.objects.filter(is_superuser=True, is_active=True):
        _tell(owner, "setu_applied", name=institute.name, city=institute.city, url=url)


def decision(institute: Institute, key: str) -> None:
    """To the applicant: `setu_approved` or `setu_declined`."""
    user = institute.applied_by
    if user is None:
        return
    page = f"/setu/{institute.slug}" if key == "setu_approved" else f"/setu/apply/{institute.slug}"
    url = texts.site_url(page, user.preferred_language)
    _tell(user, key, name=institute.name, reason=institute.reason, url=url)


def heads(institute: Institute) -> list[User]:
    people = Person.objects.of(institute).filter(
        roles__contains=[Role.HEAD.value], user__is_active=True
    )
    return [person.user for person in people.select_related("user")]


def state(institute: Institute, key: str) -> None:
    """To the heads: `setu_paused` or `setu_resumed`."""
    for head in heads(institute):
        url = texts.site_url(f"/setu/{institute.slug}", head.preferred_language)
        _tell(head, key, name=institute.name, reason=institute.reason, url=url)


def joined(person: Person) -> None:
    """To the other heads, so that a link which went to the wrong person is noticed (R7)."""
    institute = person.institute
    for head in heads(institute):
        if head.pk == person.user_id:
            continue
        language = head.preferred_language
        _tell(
            head,
            "setu_joined",
            email=False,
            person=f"{person.user.full_name} ({person.user.email})".strip(),
            name=institute.name,
            roles=role_words(person.roles, language),
            url=texts.site_url(f"/setu/{institute.slug}/people", language),
        )
