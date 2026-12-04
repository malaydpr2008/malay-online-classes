"""#36 Institute gallery and the items of `/institute/gallery` (slice 017, contracts/blocks.md).

The collections live on the `InstituteGalleryPage`; this block shows a selection of its live
version (research R4). Consent flags stay in the admin: the API never returns them (FR-020).
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError

from .common import ImageBlock, LibraryBlock, Schema, nullable, ref

CONSENT_MESSAGE = "Confirm that a guardian's consent is recorded before showing students."


def _programs() -> list[tuple[str, str]]:
    from institute.content import INSTITUTE_PROGRAMS

    return [(key, labels["en"]) for key, labels in INSTITUTE_PROGRAMS.items()]


class GalleryPhotoBlock(blocks.StructBlock):
    """A photo of the institute; one showing students needs a recorded guardian's consent."""

    api_component = "InstitutePhoto"

    image = ImageBlock(widths=(480, 800, 1200, 1600))
    caption = blocks.CharBlock(required=False, default="", max_length=160)
    shows_students = blocks.BooleanBlock(
        required=False, help_text="Tick if any student can be recognised in the photo"
    )
    guardian_consent = blocks.BooleanBlock(
        required=False,
        label="A guardian's consent is recorded",
        help_text="Required before a photo showing students can be saved (DPDP)",
    )

    class Meta:
        icon = "image"
        label = "Photo"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        if value.get("shows_students") and not value.get("guardian_consent"):
            raise StructBlockValidationError(
                block_errors={"guardian_consent": ValidationError(CONSENT_MESSAGE)}
            )
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        return {
            "image": self.child_blocks["image"].get_api_representation(value.get("image")),
            "caption": value.get("caption") or "",
        }

    @classmethod
    def api_schema(cls, components: dict[str, Schema]) -> Schema:
        return {
            "type": "object",
            "properties": {"image": nullable(ref("Image")), "caption": {"type": "string"}},
            "required": ["image", "caption"],
        }


class StudentWorkBlock(GalleryPhotoBlock):
    """A piece of student work, labelled with its program for the filter."""

    api_component = "StudentWork"

    program = blocks.ChoiceBlock(choices=_programs, required=False)

    class Meta:
        icon = "image"
        label = "Student work"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from django.utils.translation import get_language

        from institute.content import program_label

        from ..paths import DEFAULT_LANGUAGE

        data = super().get_api_representation(value, context)
        program = value.get("program") or None
        data["program"] = program
        data["program_label"] = program_label(program, get_language() or DEFAULT_LANGUAGE)
        return data

    @classmethod
    def api_schema(cls, components: dict[str, Schema]) -> Schema:
        schema = super().api_schema(components)
        schema["properties"] |= {
            "program": {"type": ["string", "null"]},
            "program_label": {"type": ["string", "null"]},
        }
        schema["required"] = [*schema["required"], "program", "program_label"]
        return schema


GALLERY_FIELDS: dict[str, Schema] = {
    "collections": {
        "type": "array",
        "description": "Non-empty collections only, in this order: photos, work, films",
        "items": {
            "oneOf": [
                {
                    "type": "object",
                    "properties": {
                        "kind": {"type": "string", "enum": ["photos"]},
                        "items": {"type": "array", "items": ref("InstitutePhoto")},
                    },
                    "required": ["kind", "items"],
                },
                {
                    "type": "object",
                    "properties": {
                        "kind": {"type": "string", "enum": ["work"]},
                        "items": {"type": "array", "items": ref("StudentWork")},
                    },
                    "required": ["kind", "items"],
                },
                {
                    "type": "object",
                    "properties": {
                        "kind": {"type": "string", "enum": ["films"]},
                        "items": {"type": "array", "items": ref("VideoBlock")},
                    },
                    "required": ["kind", "items"],
                },
            ]
        },
    },
    "programs": {
        "type": "array",
        "description": "Programs in the shown work, with counts; empty when fewer than two",
        "items": {
            "type": "object",
            "properties": {
                "key": {"type": "string"},
                "label": {"type": "string"},
                "count": {"type": "integer"},
            },
            "required": ["key", "label", "count"],
        },
    },
    "gallery_href": {
        "type": ["string", "null"],
        "description": "The live gallery page's path; null on the gallery page itself",
    },
}


class InstituteGalleryBlock(LibraryBlock):
    """#36 Institute gallery: tabs for photos, student work (filter by program) and films."""

    api_component = "InstituteGalleryBlock"

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    count = blocks.IntegerBlock(
        min_value=3, max_value=12, default=6, help_text="Items shown per collection"
    )

    class Meta:
        icon = "image"
        label = "Institute gallery"

    @classmethod
    def api_schema(cls, components: dict[str, Schema]) -> Schema:
        """The children plus the computed fields; registers the item components they reference."""
        from ..schema import block_schema

        block_schema(GalleryPhotoBlock(), components)
        block_schema(StudentWorkBlock(), components)
        properties = {
            name: block_schema(child, components) for name, child in cls().child_blocks.items()
        } | GALLERY_FIELDS
        return {"type": "object", "properties": properties, "required": list(properties)}

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from django.utils.translation import get_language

        from institute.gallery import gallery_payload

        from ..paths import DEFAULT_LANGUAGE

        data = super().get_api_representation(value, context)
        language = get_language() or DEFAULT_LANGUAGE
        return data | gallery_payload(language, value.get("count") or 6)
