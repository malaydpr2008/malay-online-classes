"""DPDP rights: "download my data" exports and account deletion after the grace period."""

from __future__ import annotations

import json
import logging
from datetime import timedelta
from typing import Any

from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from allauth.socialaccount.models import SocialAccount
from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import AuthEvent, ConsentRecord, DataExport, User
from .roles import role_names

log = logging.getLogger(__name__)


def deletion_grace() -> timedelta:
    return timedelta(days=settings.ACCOUNT_DELETION_GRACE_DAYS)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def learning_export(user: User) -> dict[str, Any]:
    """Progress and saved items (005 FR-027). The relation lookups stay here so accounts can load
    before learning; records are read whether or not the content is still public."""
    from wagtail.models import Page

    from learning.models import Bookmark, LessonProgress

    progress = LessonProgress.objects.filter(user=user).select_related("lesson")
    saved = Bookmark.objects.filter(user=user)
    titles = dict(Page.objects.filter(pk__in=saved.values("object_id")).values_list("pk", "title"))
    return {
        "progress": [
            {
                "lesson": row.lesson.title,
                "position": row.position,
                "percent": row.percent,
                "completed_at": _iso(row.completed_at),
                "last_touched_at": _iso(row.last_touched_at),
            }
            for row in progress.order_by("created_at")
        ],
        "bookmarks": [
            {"title": titles.get(row.object_id, ""), "saved_at": _iso(row.created_at)}
            for row in saved.order_by("created_at")
        ],
    }


def engagement_export(user: User) -> dict[str, Any]:
    """Comments, likes and reports (006 FR-026). Lazy for the same reason as learning_export."""
    from engagement.privacy import export_section

    return export_section(user)


def questions_export(user: User) -> list[dict[str, Any]]:
    """Suggested questions (007 FR-020). Lazy for the same reason as learning_export."""
    from qa.privacy import export_section

    return export_section(user)


def profile_details_export(user: User) -> list[dict[str, Any]]:
    """Answers to the profile questions (019 FR-020); lazy, as learning_export."""
    from profiles.privacy import export_section

    return export_section(user)


def telegram_export(user: User) -> dict[str, Any] | None:
    """The Telegram connection (020 FR-016); lazy, as learning_export."""
    from telegram.privacy import export_section

    return export_section(user)


def institutes_export(user: User) -> dict[str, Any]:
    """The institute service (formerly Vidya Setu): places and applications (024 FR-017).

    Imported lazily, as learning_export.
    """
    from setu.privacy import export_section

    return export_section(user)


def export_payload(user: User) -> dict[str, Any]:
    """Everything we hold about the user, minus secrets (password hash, TOTP keys, tokens)."""
    events = AuthEvent.objects.filter(Q(actor=user) | Q(target=user)).order_by("created_at")
    return {
        "format_version": 10,
        "generated_at": timezone.now().isoformat(),
        "profile": {
            "email": user.email,
            "full_name": user.full_name,
            "phone": user.phone,
            "phone_verified_at": _iso(user.phone_verified_at) if user.phone_verified else None,
            "bio": user.bio,
            "preferred_language": user.preferred_language,
            "date_joined": _iso(user.date_joined),
            "last_login": _iso(user.last_login),
            "has_profile_photo": bool(user.avatar),
        },
        "roles": role_names(user),
        "email_addresses": [
            {"email": e.email, "verified": e.verified, "primary": e.primary}
            for e in EmailAddress.objects.filter(user=user)
        ],
        "connected_accounts": [
            {
                "provider": a.provider,
                "uid": a.uid,
                "connected_at": _iso(a.date_joined),
                "last_login": _iso(a.last_login),
            }
            for a in SocialAccount.objects.filter(user=user)
        ],
        "two_step_verification": {
            "methods": sorted(
                Authenticator.objects.filter(user=user).values_list("type", flat=True)
            ),
        },
        "consents": [
            {
                "purpose": c.purpose,
                "action": c.action,
                "text_version": c.text_version,
                "terms_version": c.terms_version,
                "privacy_version": c.privacy_version,
                "source": c.source,
                "granted_at": _iso(c.granted_at),
                "ip_address": c.ip_address,
            }
            for c in ConsentRecord.objects.filter(user=user).order_by("granted_at")
        ],
        "security_events": [
            {
                "event": e.event,
                "at": _iso(e.created_at),
                "ip_address": e.ip_address,
                "user_agent": e.user_agent,
            }
            for e in events
        ],
        "learning": learning_export(user),
        "engagement": engagement_export(user),
        "questions": questions_export(user),
        "profile_details": profile_details_export(user),
        "telegram": telegram_export(user),
        "institutes": institutes_export(user),
        "prompts": {
            "phone_later_at": _iso(user.phone_prompt_later_at),
            "details_note_dismissed_at": _iso(user.details_note_dismissed_at),
        },
    }


def build_export(export: DataExport) -> None:
    payload = json.dumps(export_payload(export.user), ensure_ascii=False, indent=2)
    name = export.file.storage.save(f"{export.id}.json", ContentFile(payload.encode("utf-8")))
    export.mark_ready(name)


def purge_expired_exports(now: Any = None) -> int:
    """Removes ready exports past their expiry and stale unfinished ones (files and rows)."""
    now = now or timezone.now()
    stale = DataExport.objects.filter(
        Q(expires_at__lte=now) | Q(expires_at__isnull=True, created_at__lte=now - DataExport.TTL)
    )
    count = 0
    for export in stale:
        if export.file:
            export.file.delete(save=False)
        export.delete()
        count += 1
    return count


def purge_deleted_accounts(now: Any = None) -> int:
    """Deletes accounts whose grace period ended; past audit entries keep a pseudonym."""
    now = now or timezone.now()
    due = User.objects.filter(is_active=False, deletion_scheduled_for__lte=now)
    count = 0
    for user in due:
        with transaction.atomic():
            label = f"deleted-user-{user.pk}"
            AuthEvent.anonymise_actor_label(user.email, label)
            for export in DataExport.objects.filter(user=user):
                if export.file:
                    export.file.delete(save=False)
            if user.avatar:
                user.avatar.delete(save=False)
            user.delete()  # cascades: emails, social accounts, authenticators, consents, exports
            AuthEvent.objects.create(event=AuthEvent.Event.DELETION_COMPLETED, actor_label=label)
        count += 1
        log.info("purged account %s", label)
    return count


UNVERIFIED_TTL = timedelta(days=7)


def purge_unverified_accounts(now: Any = None) -> int:
    """Deletes sign-ups that never verified an email within 7 days (spec edge case).

    Conservative: never staff or role holders, never anyone who has signed in, never accounts
    with a social login or any verified address (e.g. users made with `createsuperuser`
    have no EmailAddress row but are staff, so they are skipped).
    """
    now = now or timezone.now()
    stale = (
        User.objects.filter(
            date_joined__lte=now - UNVERIFIED_TTL,
            last_login__isnull=True,
            is_staff=False,
            is_superuser=False,
            groups__isnull=True,
            deletion_scheduled_for__isnull=True,
        )
        .exclude(emailaddress__verified=True)
        .exclude(socialaccount__isnull=False)
    )
    count = 0
    for user in stale:
        user.delete()
        count += 1
    if count:
        log.info("purged %d never-verified sign-ups", count)
    return count
