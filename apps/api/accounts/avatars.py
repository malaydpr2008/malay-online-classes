"""Avatar processing: verify, centre-crop square, store as 256 x 256 WebP (data-model.md)."""

from __future__ import annotations

import io
import uuid

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 2 * 1024 * 1024
MAX_SIDE = 4000
OUTPUT_SIDE = 256
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class AvatarTooLarge(Exception):
    pass


class InvalidAvatar(Exception):
    pass


def process_avatar(upload: UploadedFile) -> ContentFile:
    if upload.size is not None and upload.size > MAX_BYTES:
        raise AvatarTooLarge
    try:
        with Image.open(upload) as probe:
            probe.verify()  # structure check without decoding everything
        upload.seek(0)
        image: Image.Image = Image.open(upload)
        if image.format not in ALLOWED_FORMATS:
            raise InvalidAvatar("Use a JPG, PNG or WebP image.")
        if max(image.size) > MAX_SIDE:
            raise InvalidAvatar(f"The image is larger than {MAX_SIDE} x {MAX_SIDE} pixels.")
        image = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise InvalidAvatar("This file is not a valid image.") from exc
    square = ImageOps.fit(image, (OUTPUT_SIDE, OUTPUT_SIDE), method=Image.Resampling.LANCZOS)
    out = io.BytesIO()
    square.save(out, "WEBP", quality=85, method=6)  # re-encoding also strips EXIF/GPS metadata
    return ContentFile(out.getvalue(), name=f"{uuid.uuid4().hex}.webp")
