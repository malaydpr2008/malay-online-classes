"""What the bot does with an update from Telegram (contracts/bot.md).

`receive` runs inside the webhook request (research R2). Nothing of the content is stored or
logged: only the update's number, its kind and the outcome (FR-018).
"""

from __future__ import annotations

import logging
import traceback
from typing import Any

from django.db import InterfaceError, OperationalError, transaction
from django.utils import timezone

from accounts.tasks import mask_address
from engagement.names import short_name

from . import linking, texts
from .linking import Outcome, Person
from .messages import REMOVE_KEYBOARD, phone_keyboard, reply
from .models import HandledUpdate, TelegramAccount

logger = logging.getLogger(__name__)
Kind = HandledUpdate.Kind
Result = tuple[str, str]


def receive(update: dict[str, Any]) -> None:
    """Handles an update once. A bug in a handler is recorded, not raised: otherwise Telegram
    would repeat the same update and hold back those behind it. A lost database does raise, so
    Telegram tries again."""
    with transaction.atomic():
        row, created = HandledUpdate.objects.get_or_create(update_id=int(update["update_id"]))
        if not created:
            return
        try:
            with transaction.atomic():
                row.kind, row.outcome = _handle(update)
        except (OperationalError, InterfaceError):
            raise
        except Exception as error:
            # the type and place only: the message could quote a phone number or a name
            where = traceback.extract_tb(error.__traceback__)[-1]
            logger.error(
                "telegram update failed: %s at %s:%s",
                type(error).__name__,
                where.filename,
                where.lineno,
            )
            row.outcome = Outcome.ERROR
        row.save(update_fields=["kind", "outcome"])


def _handle(update: dict[str, Any]) -> Result:
    membership = update.get("my_chat_member")
    if isinstance(membership, dict):
        return _membership(membership)
    message = update.get("message")
    if not isinstance(message, dict) or not _is_private(message):
        return Kind.IGNORED, Outcome.OK
    sender = message.get("from") or {}
    if not sender.get("id") or sender.get("is_bot"):
        return Kind.IGNORED, Outcome.OK
    account = (
        TelegramAccount.objects.select_for_update(of=("self",))
        .select_related("user")
        .filter(tg_user_id=sender["id"])
        .first()
    )
    if account is not None:
        language = account.user.preferred_language
    else:
        language = "hi" if str(sender.get("language_code") or "").startswith("hi") else "en"
    person = Person(
        id=int(sender["id"]),
        first_name=str(sender.get("first_name") or "")[:128],
        username=str(sender.get("username") or "")[:64],
        language=language,
    )
    words = str(message.get("text") or "").split()
    command = words[0].split("@")[0].lower() if words else ""
    if command == "/start" and len(words) > 1:
        return _start_with_code(words[1], person, account)
    if account is None:
        url = texts.site_url("/auth/signup", language)
        reply(person.id, "register_first", language, url=url)
        return (Kind.START if command == "/start" else Kind.HELP), Outcome.STRANGER
    contact = message.get("contact")
    if isinstance(contact, dict):
        return _contact(contact, person, account)
    if command == "/start":
        linking.set_updates(account, on=True, source=linking.Source.TELEGRAM)
        reply(person.id, "updates_on", language)
        return Kind.START, Outcome.OK
    if command == "/stop":
        linking.set_updates(account, on=False, source=linking.Source.TELEGRAM)
        reply(person.id, "updates_off", language)
        return Kind.STOP, Outcome.OK
    if command == "/disconnect" or " ".join(words) in texts.BUTTONS["not_mine"]:
        linking.disconnect(account, source=linking.Source.TELEGRAM)
        reply(person.id, "disconnected", language, REMOVE_KEYBOARD)
        return Kind.DISCONNECT, Outcome.OK
    reply(person.id, "help", language)
    return Kind.HELP, Outcome.OK


def _is_private(part: dict[str, Any]) -> bool:
    return (part.get("chat") or {}).get("type") == "private"


def _start_with_code(code: str, person: Person, account: TelegramAccount | None) -> Result:
    outcome, connected = linking.connect(code, person)
    if connected is not None:
        user = connected.user
        language = user.preferred_language
        # The partly hidden email is always there: the name is free text, and this line is what
        # protects someone who was sent another person's link (research R4).
        name, email = short_name(user.full_name), mask_address(user.email)
        who = f"{name} ({email})" if name else email
        reply(person.id, "connected", language, phone_keyboard(language), account=who)
    elif outcome == Outcome.TAKEN:
        reply(person.id, "taken", person.language)
    elif account is not None:  # the same link pressed again
        reply(person.id, "help", person.language)
    else:
        url = texts.site_url("/me/telegram", person.language)
        reply(person.id, "code_expired", person.language, url=url)
    return Kind.START, outcome


def _contact(contact: dict[str, Any], person: Person, account: TelegramAccount) -> Result:
    language = person.language
    answer = linking.verify_phone(account, contact, person)
    if answer == "phone_mismatch":
        url = texts.site_url("/me", language)
        reply(person.id, answer, language, phone_keyboard(language), url=url)
        return Kind.CONTACT, Outcome.MISMATCH
    if answer == "own_number_only":
        reply(person.id, answer, language, phone_keyboard(language))
        return Kind.CONTACT, Outcome.NOT_OWN_CONTACT
    reply(person.id, answer, language, REMOVE_KEYBOARD)
    return Kind.CONTACT, Outcome.OK


def _membership(change: dict[str, Any]) -> Result:
    """The person blocked or unblocked the bot. Groups come with slice 021."""
    if not _is_private(change):
        return Kind.IGNORED, Outcome.OK
    status = (change.get("new_chat_member") or {}).get("status")
    accounts = TelegramAccount.objects.filter(tg_user_id=change["chat"]["id"])
    if status == "kicked":
        accounts.filter(blocked_at=None).update(blocked_at=timezone.now())
        return Kind.BLOCKED, Outcome.OK
    if status == "member":
        accounts.update(blocked_at=None)
        return Kind.UNBLOCKED, Outcome.OK
    return Kind.IGNORED, Outcome.OK
