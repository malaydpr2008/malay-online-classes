"""tusd HTTP hook handlers (research R2, R3; tusd v2 hook JSON).

pre-create: refuse uploads without a valid ticket, over the size limit or of the wrong type, before
any byte is stored. post-finish: move the file to the private originals volume, create (or update)
the asset and queue processing. Responses follow tusd's hook response format.
"""

from __future__ import annotations

import logging
import re
import shutil
from pathlib import Path, PurePath
from typing import Any

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from . import tickets
from .models import Status, VideoAsset

logger = logging.getLogger(__name__)
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SAFE_NAME = re.compile(r"[^A-Za-z0-9._ -]+")


def reject(status: int, message: str) -> dict[str, Any]:
    return {"RejectUpload": True, "HTTPResponse": {"StatusCode": status, "Body": message}}


def _ticket_for(upload: dict[str, Any]) -> tuple[tickets.Ticket | None, dict[str, Any] | None]:
    try:
        ticket = tickets.read((upload.get("MetaData") or {}).get("ticket", ""))
    except tickets.InvalidTicket:
        return None, reject(403, "Upload not authorised: reload the upload page.")
    user = get_user_model().objects.filter(pk=ticket.user_id, is_active=True).first()
    if user is None or not user.has_perm("videos.add_videoasset"):
        return None, reject(403, "You no longer have permission to upload videos.")
    return ticket, None


def pre_create(upload: dict[str, Any]) -> dict[str, Any]:
    ticket, error = _ticket_for(upload)
    if error or ticket is None:
        return error or reject(403, "Upload not authorised.")
    size = int(upload.get("Size") or 0)
    if size > min(ticket.max_bytes, settings.VIDEO_MAX_BYTES):
        return reject(413, "The file is larger than the upload limit.")
    filename = (upload.get("MetaData") or {}).get("filename", "")
    if not tickets.extension_allowed(filename):
        return reject(415, "Only MP4, MOV, MKV and WebM videos can be uploaded.")
    return {}


def post_finish(upload: dict[str, Any]) -> dict[str, Any]:
    upload_id = str(upload.get("ID") or "")
    if not SAFE_ID.match(upload_id):
        return reject(400, "Unexpected upload id.")
    ticket, error = _ticket_for(upload)
    if error or ticket is None:
        return error or reject(403, "Upload not authorised.")
    if VideoAsset.objects.filter(tus_upload_id=upload_id).exists():
        return {}  # tusd retried the hook; the first call did the work

    source = Path(settings.UPLOADS_ROOT) / upload_id
    filename = PurePath((upload.get("MetaData") or {}).get("filename") or "video.mp4").name
    safe_name = SAFE_NAME.sub("_", filename)[-120:] or "video.mp4"
    with transaction.atomic():
        if ticket.asset_id:
            video = VideoAsset.objects.select_for_update().get(pk=ticket.asset_id)
        else:
            video = VideoAsset(title=PurePath(filename).stem[:200] or "Untitled video",
                               created_by_id=ticket.user_id)  # fmt: skip
        video.tus_upload_id = upload_id
        video.original_name = filename[:255]
        video.size_bytes = int(upload.get("Size") or 0)
        video.save()
        relative = f"{video.pk}/{upload_id}-{safe_name}"
        target = Path(settings.VIDEO_ORIGINALS_ROOT) / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        Path(f"{source}.info").unlink(missing_ok=True)
        previous = video.original_path
        video.original_path = relative
        if video.status in (Status.FAILED, Status.READY) and video.stream_path == "":
            video.status = Status.UPLOADED
        video.save(update_fields=["original_path", "status", "updated_at"])
        if previous and previous != relative:
            (Path(settings.VIDEO_ORIGINALS_ROOT) / previous).unlink(missing_ok=True)

        from .tasks import process

        transaction.on_commit(lambda: process.delay(video.pk))
    logger.info("videos: upload %s stored as asset %s", upload_id, video.pk)
    return {}


HANDLERS = {"pre-create": pre_create, "post-finish": post_finish}


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    handler = HANDLERS.get(str(payload.get("Type")))
    upload = (payload.get("Event") or {}).get("Upload") or {}
    return handler(upload) if handler else {}
