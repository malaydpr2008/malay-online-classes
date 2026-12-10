"""Groups, channels, posts and events for the slice 021 and 022 tests: what Telegram would send, and
ready rows."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.contrib.auth.models import Group
from django.utils import timezone
from wagtail.documents import get_document_model
from wagtail.images import get_image_model
from wagtail.images.tests.utils import get_test_image_file

from accounts import roles
from cms.tests.factories import staff_client
from telegram import chats, fake
from telegram.models import (
    Chat,
    Event,
    Post,
    PostButton,
    PostPhoto,
    SavedText,
    TelegramAccount,
    Topic,
)

from .conftest import _ids, make

GROUP = -1_001_000
STAFF_CHAT = 800_001
ADMIN = "admin@example.com"
ALL_RIGHTS = sorted({**chats.GROUP_RIGHTS, **chats.TOPIC_RIGHTS, **chats.CHANNEL_RIGHTS})


def _update(**part: Any) -> dict[str, Any]:
    return {"update_id": next(_ids), **part}


def about(chat: int = GROUP, kind: str = "supergroup", title: str = "Class 9", **more: Any) -> Any:
    return {"id": chat, "type": kind, "title": title, **more}


def bot_in(
    by: int, status: str = "administrator", rights: list[str] | None = None, **chat: Any
) -> dict[str, Any]:
    """`my_chat_member` of a group; the fake Telegram then says the same when it is asked."""
    where = about(**chat)
    held = ALL_RIGHTS if rights is None else rights
    fake.set_chat(where["id"], rights=held, **{k: v for k, v in where.items() if k != "id"})
    new = {"status": status, **dict.fromkeys(held, True)}
    return _update(my_chat_member={"chat": where, "from": {"id": by}, "new_chat_member": new})


def said(chat: int = GROUP, by: int = 999, **content: Any) -> dict[str, Any]:
    """A message in a group."""
    sender = {"id": by, "first_name": "Somebody", "is_bot": False}
    return _update(message={"chat": about(chat), "from": sender, **content})


def moved(person: int, status: str, chat: int = GROUP, **more: Any) -> dict[str, Any]:
    new = {"status": status, "user": {"id": person}, **more}
    return _update(
        chat_member={"chat": about(chat), "from": {"id": person}, "new_chat_member": new}
    )


def asks(person: int, chat: int = GROUP, language: str = "en") -> dict[str, Any]:
    sender = {"id": person, "first_name": "Secret Name", "language_code": language}
    return _update(chat_join_request={"chat": about(chat), "from": sender, "user_chat_id": person})


def make_chat(tg_chat_id: int = GROUP, **fields: Any) -> Chat:
    values = {"kind": "supergroup", "title": f"Chat {abs(tg_chat_id)}", "rights": ALL_RIGHTS}
    return Chat.objects.create(tg_chat_id=tg_chat_id, **{**values, **fields})


def make_topic(chat: Chat, name: str = "Algebra", thread_id: int = 77) -> Topic:
    return Topic.objects.create(chat=chat, name=name, thread_id=thread_id)


def image(title: str = "Photo") -> Any:
    return get_image_model().objects.create(title=title, file=get_test_image_file())


def document(content: bytes = b"%PDF-1.4 notes", name: str = "notes.pdf") -> Any:
    from django.core.files.base import ContentFile

    return get_document_model().objects.create(title="Notes", file=ContentFile(content, name))


def make_post(
    *chosen: Chat, photos: int = 0, buttons: tuple[tuple[str, str], ...] = (), **fields: Any
) -> Post:
    fields.setdefault("body", "<p>New <b>class</b> today</p>")
    if photos:
        fields["kind"] = "photos"
    made: Post = Post.objects.create(targets=[str(chat.pk) for chat in chosen], **fields)
    for order in range(photos):
        PostPhoto.objects.create(post=made, image=image(), sort_order=order)
    for order, (label, url) in enumerate(buttons):
        PostButton.objects.create(post=made, label=label, url=url, sort_order=order)
    return Post.objects.get(pk=made.pk)


def connected(email: str, tg_user_id: int, role: str = "", **fields: Any) -> Any:
    """A registered member (or staff, with a role) who connected this Telegram."""
    user = make(email, **fields)
    if role:
        user.groups.add(Group.objects.get(name=role))
    TelegramAccount.objects.create(user=user, tg_user_id=tg_user_id, first_name="T")
    return user


def admin_client() -> Any:
    return staff_client(ADMIN, roles.ADMIN)


# ── slice 022 ────────────────────────────────────────────────────────────────────────────────


def make_event(*chosen: Chat, hours: float = 48, **fields: Any) -> Event:
    """Starts in 48 hours unless told otherwise."""
    values = {
        "title": "Doubt session",
        "starts_at": timezone.now() + timedelta(hours=hours),
        "place": "Our centre",
        "targets": [str(chat.pk) for chat in chosen],
    }
    return Event.objects.create(**{**values, **fields})


def make_text(name: str = "Holiday", **fields: Any) -> SavedText:
    values = {"body": "<p>No class tomorrow</p>", "body_hi": "<p>कल कक्षा नहीं</p>"}
    return SavedText.objects.create(name=name, **{**values, **fields})


def taps(event: Event, letter: str, person: int, language: str = "en") -> dict[str, Any]:
    """Somebody taps Going (g), Maybe (m) or Can't (n) under the announcement."""
    sender = {"id": person, "first_name": "Secret Name", "language_code": language}
    query = {"id": f"q{person}", "from": {**sender, "is_bot": False}}
    return _update(callback_query={**query, "data": f"e:{event.pk}:{letter}"})
