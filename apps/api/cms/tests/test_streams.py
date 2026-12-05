"""Slice 018a: library streams leave out blocks with nothing to show and find saved-block placements."""

from typing import Any

from wagtail import blocks

from cms.blocks import PageBodyBlock
from cms.blocks.streams import LibraryStreamBlock, saved_block_ids


class _Maybe(blocks.StructBlock):
    text = blocks.CharBlock(required=False, default="")

    def get_api_representation(self, value: Any, context: Any = None) -> Any:
        return {"text": value["text"]} if value["text"] else None


class _Stream(LibraryStreamBlock):
    maybe = _Maybe()


def test_children_with_nothing_to_show_are_left_out():
    stream = _Stream()
    value = stream.to_python(
        [
            {"type": "maybe", "id": "a", "value": {"text": "shown"}},
            {"type": "maybe", "id": "b", "value": {"text": ""}},
        ]
    )
    assert stream.get_api_representation(value) == [
        {"type": "maybe", "id": "a", "value": {"text": "shown"}}
    ]
    assert stream.get_api_representation(None) == []


def test_saved_block_ids_found_at_any_depth():
    raw = [
        {"type": "saved_block", "id": "1", "value": 7},
        {
            "type": "section",
            "id": "2",
            "value": {"columns": [{"blocks": [{"type": "saved_block", "id": "3", "value": 9}]}]},
        },
        {"type": "rich_text", "id": "4", "value": {"body": "saved_block"}},
    ]
    assert sorted(saved_block_ids(raw)) == [7, 9]


def test_body_streams_are_library_streams():
    assert isinstance(PageBodyBlock(), LibraryStreamBlock)
