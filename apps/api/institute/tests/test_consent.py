"""Slice 017 FR-020 (research R7): a photo showing students needs a recorded guardian's consent."""

import pytest
from wagtail.blocks import StructBlockValidationError

from cms.blocks.institute_gallery import CONSENT_MESSAGE, GalleryPhotoBlock, StudentWorkBlock
from courses.tests.factories import make_image

pytestmark = pytest.mark.django_db


def raw(image_pk: int, **flags):
    return {
        "image": {"image": image_pk, "alt": "Students drawing", "decorative": False},
        "caption": "Drawing class",
        "shows_students": False,
        "guardian_consent": False,
        **flags,
    }


@pytest.mark.parametrize("block_class", [GalleryPhotoBlock, StudentWorkBlock])
def test_students_without_consent_are_refused(block_class):
    block = block_class()
    image = make_image()
    with pytest.raises(StructBlockValidationError) as caught:
        block.clean(block.to_python(raw(image.pk, shows_students=True)))
    assert CONSENT_MESSAGE in str(caught.value.block_errors["guardian_consent"])


@pytest.mark.parametrize("block_class", [GalleryPhotoBlock, StudentWorkBlock])
def test_with_consent_or_without_students_it_saves(block_class):
    block = block_class()
    image = make_image()
    assert block.clean(block.to_python(raw(image.pk, shows_students=True, guardian_consent=True)))
    assert block.clean(block.to_python(raw(image.pk)))


def test_consent_flags_never_reach_the_api():
    block = StudentWorkBlock()
    image = make_image()
    value = block.to_python({**raw(image.pk, shows_students=True, guardian_consent=True),
                             "program": "animation"})  # fmt: skip
    data = block.get_api_representation(value)
    assert set(data) == {"image", "caption", "program", "program_label"}
    assert data["program"] == "animation"
    assert data["image"]["alt"] == "Students drawing"
