"""Slice 018a US1: Section block #38 (contracts/blocks.md, FR-001 to FR-009, FR-028)."""

from typing import Any

import pytest
from wagtail.blocks import StructBlockValidationError

from blog.models import ArticlePage
from cms.blocks import (
    ArticleBodyBlock,
    ArticleSectionContentBlock,
    CourseAboutBlock,
    LessonBodyBlock,
    PageBodyBlock,
    SectionContentBlock,
)
from cms.blocks.section import COLUMN_COUNT
from cms.schema import page_body_components

from .factories import rich_text

pytestmark = pytest.mark.django_db


def column(*children: dict[str, Any]) -> dict[str, Any]:
    return {"blocks": [{"type": c["type"], "value": c["value"]} for c in children]}


def text(html: str = "<p>Hello</p>") -> dict[str, Any]:
    return rich_text(html)


def section(
    layout: str = "1-1", columns: list[dict[str, Any]] | None = None, **extra: Any
) -> dict[str, Any]:
    return {
        "heading": {"eyebrow": "", "title": "", "subtitle": "", "align": "start"},
        "layout": layout,
        "align": "start",
        "background": {"image": None, "alt": "", "decorative": False},
        "columns": columns if columns is not None else [column(text()), column(text())],
        **extra,
    }


def rep(value: dict[str, Any], stream: Any = None) -> list[dict[str, Any]]:
    stream = stream or PageBodyBlock()
    data = stream.to_python([{"type": "section", "value": value}])
    return stream.get_api_representation(stream.clean(data))


def test_layouts_and_column_counts():
    assert COLUMN_COUNT == {"1": 1, "1-1": 2, "2-1": 2, "1-2": 2, "1-1-1": 3, "1-1-1-1": 4}


def test_more_column_areas_than_the_layout_has_are_refused():
    block = PageBodyBlock().child_blocks["section"]
    value = block.to_python(section("1-1", [column(text())] * 3))
    with pytest.raises(StructBlockValidationError) as error:
        block.clean(value)
    assert "columns" in error.value.block_errors


def test_fewer_columns_are_padded_to_the_layout():
    [item] = rep(section("1-1-1", [column(text())]))
    assert item["type"] == "section"
    columns = item["value"]["columns"]
    assert len(columns) == 3
    assert columns[1] == {"blocks": []} and columns[2] == {"blocks": []}
    assert columns[0]["blocks"][0]["type"] == "rich_text"
    assert set(columns[0]["blocks"][0]["value"]["options"]) >= {"anchor_id", "visible_on"}


def test_a_section_with_nothing_to_show_is_left_out():
    assert rep(section("1-1", [column(), column()])) == []


def test_heading_is_null_when_empty_and_shown_otherwise():
    [item] = rep(section())
    assert item["value"]["heading"] is None
    heading = {"eyebrow": "New", "title": "Summer classes", "subtitle": "", "align": "center"}
    [item] = rep(section(heading=heading))
    assert item["value"]["heading"] == heading


def test_section_value_matches_its_schema():
    [item] = rep(section())
    schema = page_body_components()["SectionBlock"]
    assert set(item["value"]) == set(schema["properties"])
    assert schema["properties"]["layout"]["enum"] == ["1", "1-1", "2-1", "1-2", "1-1-1", "1-1-1-1"]
    assert schema["properties"]["align"]["enum"] == ["start", "center", "end"]


def test_column_content_sets():
    page_set = set(SectionContentBlock.base_blocks)
    assert not page_set & {"hero", "announcement", "continue_learning", "section", "columns"}
    assert {"rich_text", "feature_grid", "cta_banner", "course_carousel", "image_text"} <= page_set
    article_set = set(ArticleSectionContentBlock.base_blocks)
    assert "section" not in article_set and "columns" not in article_set
    assert article_set <= set(ArticleBodyBlock.base_blocks)
    assert "upi_donation" in article_set and "contact_map" not in article_set


def test_section_is_offered_on_pages_and_articles_but_not_lessons():
    assert "section" in PageBodyBlock.base_blocks
    assert "section" in ArticleBodyBlock.base_blocks
    assert "section" not in LessonBodyBlock.base_blocks
    assert "section" not in CourseAboutBlock.base_blocks
    assert ArticlePage._meta.get_field("body").stream_block.child_blocks["section"]
    components = page_body_components()
    assert "ArticleSectionBlock" in components and "ArticleSectionColumn" in components


def test_article_section_renders():
    [item] = rep(section("2-1"), ArticleBodyBlock())
    assert item["value"]["layout"] == "2-1" and len(item["value"]["columns"]) == 2
