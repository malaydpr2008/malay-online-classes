"""Dev/CI sample for `/institute/gallery` (`seed_cms --gallery-sample`, slice 017 T024).

Generated images only (no media in git, no real children): flat colour cards with a label. Never
runs in production (the command refuses). Idempotent: the gallery's collections are replaced.
"""

from __future__ import annotations

import io

from django.core.files.images import ImageFile
from PIL import Image as PILImage
from PIL import ImageDraw
from wagtail.images.models import Image

from .content import ensure_institute_page
from .models import InstituteGalleryPage

# (label, colour, program) — student work spans two programs so the filter shows
PHOTOS = [("Classroom", (11, 27, 63)), ("Library", (40, 90, 140)), ("Art room", (120, 70, 30)),
          ("Prize day", (30, 110, 80))]  # fmt: skip
WORK = [("Still life", (200, 120, 40), "art"), ("Flip book", (60, 60, 160), "animation"),
        ("Portrait", (170, 60, 90), "art"), ("Walk cycle", (40, 130, 150), "animation"),
        ("Landscape", (90, 140, 60), "art"),
        ("Bouncing ball", (130, 50, 140), "animation")]  # fmt: skip
FILM_URL = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"  # a Creative Commons film (Big Buck Bunny)


def _image(title: str, colour: tuple[int, int, int]) -> Image:
    existing = Image.objects.filter(title=f"Gallery sample: {title}").first()
    if existing is not None:
        return existing
    buffer = io.BytesIO()
    canvas = PILImage.new("RGB", (1200, 900), colour)
    ImageDraw.Draw(canvas).text((60, 60), title, fill=(255, 255, 255))
    canvas.save(buffer, "PNG")
    name = f"gallery-sample-{title.lower().replace(' ', '-')}.png"
    return Image.objects.create(title=f"Gallery sample: {title}", file=ImageFile(buffer, name=name))


def _photo(title: str, colour: tuple[int, int, int], students: bool = False) -> dict:
    return {
        "image": {"image": _image(title, colour).pk, "alt": title, "decorative": False},
        "caption": title,
        "shows_students": students,
        "guardian_consent": students,  # the sample confirms consent where it marks students
    }


def publish_gallery_sample() -> InstituteGalleryPage:
    institute = ensure_institute_page()
    gallery = InstituteGalleryPage.objects.filter(locale=institute.locale).first()
    if gallery is None:
        from .content import ensure_gallery_page

        gallery = ensure_gallery_page(institute)
    gallery = gallery.specific
    gallery.photos = [
        {"type": "photo", "value": _photo(title, colour, students=i == 3)}
        for i, (title, colour) in enumerate(PHOTOS)
    ]
    gallery.student_work = [
        {"type": "work", "value": {**_photo(title, colour), "program": program}}
        for title, colour, program in WORK
    ]
    poster = _image("Film poster", (20, 20, 20)).pk
    gallery.films = [
        {
            "type": "film",
            "value": {
                "provider": "youtube",
                "video": None,
                "url": FILM_URL,
                "title": "Big Buck Bunny",
                "caption": "",
                "poster": {"image": poster, "alt": "", "decorative": True},
            },
        }
    ]
    gallery.save_revision().publish()
    # the Hindi translation stays a draft: Hindi visitors see the English collections (fallback)
    return gallery
