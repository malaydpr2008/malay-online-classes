"""Telegram's refusals in plain words, with what to do (slice 021 research R8). Staff only."""

from __future__ import annotations

from .client import Outage, RetryAfter, TelegramError

REMOVED = "The bot isn't in this chat any more. Add it again in Telegram."
SILENCED = (
    "The bot isn't allowed to do this here. Make it an admin with the rights on the chat's page."
)
NO_ANSWER = "Telegram didn't answer. Look in the chat before trying again: the post may be there."
NO_ANSWER_MEMBER = "Telegram didn't answer: this person may have it, or not."
UNREACHABLE = "Telegram can't be reached right now. Try again in a minute."

# a part of Telegram's description (lower case) → our words; the first match wins
KNOWN = (
    ("bot was kicked", REMOVED),
    ("bot is not a member", REMOVED),
    ("chat not found", REMOVED),
    ("group chat was deactivated", "This group no longer exists in Telegram."),
    ("bot was blocked", "The bot is blocked there."),
    ("topic_closed", "This topic is closed. Open it in Telegram, or choose another."),
    ("message thread not found", "This topic no longer exists. Choose another."),
    ("topic_deleted", "This topic no longer exists. Choose another."),
    ("message can't be deleted", "Telegram keeps it: give the bot the right to delete messages."),
    ("message to edit not found", "The message was already deleted in Telegram."),
    ("message to pin not found", "The message was already deleted in Telegram."),
    ("hide_requester_missing", "The person took their request back, or it was already decided."),
    ("user_already_participant", "The person is already in the chat."),
    ("user is an administrator", "An admin of the chat can't be muted or removed."),
    ("can't remove chat owner", "The owner of the chat can't be muted or removed."),
    ("not enough rights", SILENCED),
    ("need administrator rights", SILENCED),
    ("have no rights to send", SILENCED),
    ("chat_admin_required", SILENCED),
    ("chat_write_forbidden", SILENCED),
    ("method is available only for supergroups", "Telegram allows this only in larger groups."),
)


def plain(error: TelegramError) -> str:
    if isinstance(error, Outage):
        return NO_ANSWER if error.maybe_done else UNREACHABLE
    if isinstance(error, RetryAfter):
        return f"Telegram asks us to slow down. Try again in {error.seconds} seconds."
    said = error.reason.lower()
    for part, words in KNOWN:
        if part in said:
            return words
    said = error.reason.removeprefix("Bad Request: ").removeprefix("Forbidden: ")
    return f"Telegram refused: {said[:200]}" if said else "Telegram refused."
