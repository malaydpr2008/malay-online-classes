"""The paper of an application: checked, and photos drawn again without their hidden data (R6)."""

from __future__ import annotations

import io

from django.core.files.uploadedfile import UploadedFile
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Institute, Paper

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 60_000_000  # a phone's 50 megapixels fit
LONGEST_SIDE = 2000
PHOTO_FORMATS = {"JPEG", "PNG", "WEBP"}


class BadPaper(ValueError):
    """`str()` is the code the website has words for."""


def read(upload: UploadedFile) -> tuple[bytes, str]:
    """(content, kind) as it is stored."""
    if (upload.size or 0) > MAX_BYTES:
        raise BadPaper("too_large")
    start = upload.read(5)
    upload.seek(0)
    if start == b"%PDF-":
        return upload.read(), Paper.Kind.PDF
    try:
        photo: Image.Image = Image.open(upload)
        if photo.format not in PHOTO_FORMATS or photo.width * photo.height > MAX_PIXELS:
            raise BadPaper("not_readable")
        photo = ImageOps.exif_transpose(photo).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise BadPaper("not_readable") from error
    photo.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
    out = io.BytesIO()
    photo.save(out, "JPEG", quality=85)  # a new file: no place, time or camera in it
    return out.getvalue(), Paper.Kind.PHOTO


def keep(institute: Institute, paper: tuple[bytes, str]) -> None:
    Paper.objects.of(institute).delete()
    Paper.objects.create(institute=institute, content=paper[0], kind=paper[1])
