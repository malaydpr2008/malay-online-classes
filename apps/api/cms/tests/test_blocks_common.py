"""Shared sub-blocks: links, images (alt rule, FR-010), buttons, options."""

import io

import pytest
from django.core.files.images import ImageFile
from PIL import Image as PILImage
from wagtail.blocks import StructBlockValidationError
from wagtail.images.models import Image

from cms.blocks.common import CtaBlock, ImageBlock, LinkBlock

from .factories import build_site

pytestmark = pytest.mark.django_db


def make_image(width: int = 1000, height: int = 600) -> Image:
    buffer = io.BytesIO()
    PILImage.new("RGB", (width, height), (11, 27, 63)).save(buffer, "PNG")
    return Image.objects.create(title="test", file=ImageFile(buffer, name="test.png"))


def test_link_needs_label_and_exactly_one_target():
    block = LinkBlock(optional=False)
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python({"label": "x", "page": None, "url": ""}))
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python({"label": "", "page": None, "url": "/courses"}))
    assert block.clean(block.to_python({"label": "Courses", "page": None, "url": "/courses"}))


def test_optional_link_may_be_empty_and_is_null_in_the_api():
    block = LinkBlock()
    value = block.clean(block.to_python({"label": "", "page": None, "url": ""}))
    assert block.get_api_representation(value) is None


def test_link_representation_internal_and_external():
    site = build_site()
    block = LinkBlock()
    page_link = block.to_python({"label": "About", "page": site["about"].pk, "url": ""})
    assert block.get_api_representation(page_link) == {
        "label": "About",
        "href": "/about",
        "external": False,
    }
    url_link = block.to_python({"label": "YT", "page": None, "url": "https://youtube.com/x"})
    assert block.get_api_representation(url_link) == {
        "label": "YT",
        "href": "https://youtube.com/x",
        "external": True,
    }


def test_link_url_must_be_a_path_or_url():
    block = LinkBlock()
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python({"label": "x", "page": None, "url": "courses"}))


def test_image_requires_alt_unless_decorative():
    image = make_image()
    block = ImageBlock()
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python({"image": image.pk, "alt": " ", "decorative": False}))
    assert block.clean(block.to_python({"image": image.pk, "alt": "", "decorative": True}))
    assert block.clean(block.to_python({"image": image.pk, "alt": "A class", "decorative": False}))
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python({"image": None, "alt": "", "decorative": False}))
    assert ImageBlock(optional=True).clean(
        block.to_python({"image": None, "alt": "", "decorative": False})
    )


def test_image_payload_has_modern_formats_and_dimensions(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    image = make_image(1000, 600)
    block = ImageBlock(widths=(480, 800, 1600))
    data = block.get_api_representation(
        block.to_python({"image": image.pk, "alt": "Class", "decorative": False})
    )
    assert data is not None
    assert data["alt"] == "Class"
    assert (data["width"], data["height"]) == (800, 480)
    assert [source["type"] for source in data["sources"]] == ["image/avif", "image/webp"]
    # no upscaling: widths above the original are capped at the original width
    assert "1000w" in data["sources"][1]["srcset"] and "1600w" not in data["sources"][1]["srcset"]
    assert data is not None
    decorative = block.get_api_representation(
        block.to_python({"image": image.pk, "alt": "x", "decorative": True})
    )
    assert decorative is not None and decorative["alt"] == ""


def test_required_button_needs_a_link():
    with pytest.raises(StructBlockValidationError):
        block = CtaBlock(optional=False)
        block.clean(
            block.to_python({"link": {"label": "", "page": None, "url": ""}, "style": "primary"})
        )
