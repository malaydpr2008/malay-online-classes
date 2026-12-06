"""Slice 018a US2: Button row #40 (FR-019)."""

import pytest
from wagtail.blocks import StreamBlockValidationError, StructBlockValidationError

from cms.blocks import (
    ArticleBodyBlock,
    ArticleSectionContentBlock,
    LessonBodyBlock,
    PageBodyBlock,
    SectionContentBlock,
)
from cms.blocks.columns import ColumnContentBlock
from cms.schema import page_body_components

from .factories import OPTIONS, cta

pytestmark = pytest.mark.django_db


def row(*buttons: dict, align: str = "center") -> dict:
    return {"buttons": list(buttons), "align": align, "options": OPTIONS}


def test_offered_everywhere_but_lessons():
    for stream in (PageBodyBlock, ArticleBodyBlock, ColumnContentBlock):
        assert "button_row" in stream.base_blocks
    for stream in (SectionContentBlock, ArticleSectionContentBlock):
        assert "button_row" in stream.base_blocks
    assert "button_row" not in LessonBodyBlock.base_blocks


def test_one_to_three_buttons():
    block = PageBodyBlock().child_blocks["button_row"]
    with pytest.raises((StructBlockValidationError, StreamBlockValidationError)):
        block.clean(block.to_python(row()))
    with pytest.raises((StructBlockValidationError, StreamBlockValidationError)):
        block.clean(block.to_python(row(*[cta("Go", "/courses")] * 4)))
    assert block.clean(block.to_python(row(cta("Go", "/courses"))))


def test_representation_and_schema():
    block = PageBodyBlock().child_blocks["button_row"]
    value = block.to_python(row(cta("Courses", "/courses"), cta("Donate", "/donate", "secondary")))
    result = block.get_api_representation(value)
    assert result["align"] == "center"
    assert [b["style"] for b in result["buttons"]] == ["solid", "outline"]
    assert set(result) == set(page_body_components()["ButtonRowBlock"]["properties"])


def test_a_row_with_no_shown_buttons_is_left_out():
    stream = PageBodyBlock()
    data = stream.to_python([{"type": "button_row", "value": row(cta("Gone", "", "primary"))}])
    assert stream.get_api_representation(data) == []
