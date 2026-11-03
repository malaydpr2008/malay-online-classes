from __future__ import annotations

from typing import Any

from wagtail import blocks
from wagtail.documents.blocks import DocumentChooserBlock

from .common import LibraryBlock

DOCUMENT_SCHEMA = {"$ref": "#/components/schemas/DocumentRef"}


class DownloadItemBlock(blocks.StructBlock):
    document = DocumentChooserBlock()
    label = blocks.CharBlock(
        required=False,
        default="",
        max_length=120,
        help_text="Optional; defaults to the file's title",
    )


class DownloadsBlock(LibraryBlock):
    """#22 Download / resource list — document cards with type and size (research R13)."""

    api_component = "DownloadsBlock"
    api_fields = {"items": {"type": "array", "items": DOCUMENT_SCHEMA}}

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    items = blocks.ListBlock(DownloadItemBlock(), min_num=1, max_num=20)

    class Meta:
        icon = "download"
        label = "Downloads"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from courses.api import document_ref
        from courses.documents import is_public

        data = super().get_api_representation(value, context)
        items = []
        for item in value.get("items") or []:
            document = item.get("document")
            if document is None or not is_public(document):
                continue  # never list documents of unpublished content
            ref = document_ref(document)
            if item.get("label"):
                ref["title"] = item["label"]
            items.append(ref)
        data["items"] = items
        return data
