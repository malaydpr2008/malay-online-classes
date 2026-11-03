"""Blocks added in slice 003 (specs/003-course-catalog/contracts/blocks.md)."""

import pytest
from wagtail.blocks import StreamBlockValidationError, StructBlockValidationError
from wagtail.models import Locale

from cms.blocks import LessonBodyBlock, PageBodyBlock
from cms.blocks.code import CodeBlock, parse_highlight, tokenize
from cms.blocks.course_listing import CourseCarouselBlock, PathShowcaseBlock
from cms.blocks.downloads import DownloadsBlock
from cms.blocks.table import TableBlock, parse_rows
from cms.blocks.tabs import TabsBlock
from courses.models import CourseResource, LearningPath, PathItem
from courses.tests.factories import course, make_document, site, subject

from .factories import OPTIONS
from .test_blocks import check_against_schema

pytestmark = pytest.mark.django_db


def api(block, raw):
    return block.get_api_representation(block.to_python(raw))


def test_code_tokens_and_highlight():
    lines = tokenize('def f(x):\n    return "hi"  # done', "python")
    assert lines[0][0] == {"c": "k", "t": "def"}
    assert {"c": "f", "t": "f"} in lines[0]
    assert any(token["c"] == "s" for token in lines[1])
    assert any(token["c"] == "c" for token in lines[1])
    assert "".join(token["t"] for token in lines[1]) == '    return "hi"  # done'
    assert parse_highlight("1, 3-4", 5) == [1, 3, 4]
    with pytest.raises(ValueError):
        parse_highlight("2-9", 5)


def test_code_block_shape_and_validation():
    block = CodeBlock()
    raw = {
        "language": "python",
        "filename": "hello.py",
        "code": "print('a')\nprint('b')",
        "highlight_lines": "2",
        "options": OPTIONS,
    }
    data = api(block, raw)
    check_against_schema(data, "CodeBlock")
    assert data["highlight"] == [2] and len(data["lines"]) == 2
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python({**raw, "highlight_lines": "7"}))


def test_table_rows_are_parsed_and_limited():
    assert parse_rows("Fee | Amount\n| Exam | 200 |\nBooks") == [
        ["Fee", "Amount"],
        ["Exam", "200"],
        ["Books", ""],
    ]
    block = TableBlock()
    raw = {
        "caption": "Fees",
        "header_row": True,
        "first_col_header": False,
        "striped": True,
        "rows": "A | B\n1 | 2",
        "options": OPTIONS,
    }
    data = api(block, raw)
    check_against_schema(data, "TableBlock")
    assert data["rows"] == [["A", "B"], ["1", "2"]]
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python({**raw, "rows": " | ".join("x" * 13)}))


def tab(title, html="<p>x</p>"):
    return {
        "title": title,
        "blocks": [{"type": "rich_text", "value": {"body": html, "options": OPTIONS}}],
    }


def test_tabs_need_two_to_six_distinct_titles():
    block = TabsBlock()
    data = api(block, {"tabs": [tab("English"), tab("हिंदी")], "options": OPTIONS})
    check_against_schema(data, "TabsBlock")
    assert [t["title"] for t in data["tabs"]] == ["English", "हिंदी"]
    for tabs in ([tab("One")], [tab("Same"), tab("same")]):
        with pytest.raises((StructBlockValidationError, ValueError, Exception)):
            block.clean(block.to_python({"tabs": tabs, "options": OPTIONS}))


def test_downloads_drop_documents_of_unpublished_content():
    site()
    page = course()
    public_doc, draft_doc = make_document("Public"), make_document("Draft", "draft.pdf")
    CourseResource.objects.create(page=page, document=public_doc)
    page.save()
    draft = course("Draft", "draft", publish=False)
    CourseResource.objects.create(page=draft, document=draft_doc)
    draft.save()
    block = DownloadsBlock()
    raw = {
        "heading": "",
        "items": [
            {"document": public_doc.pk, "label": "Sheet"},
            {"document": draft_doc.pk, "label": ""},
        ],
        "options": OPTIONS,
    }
    data = api(block, raw)
    check_against_schema(data, "DownloadsBlock")
    assert [item["title"] for item in data["items"]] == ["Sheet"]


def carousel(**extra):
    return {
        "heading": "Maths",
        "source": "featured",
        "subject": None,
        "tag": None,
        "courses": [],
        "limit": 8,
        "card_size": "m",
        "see_all": True,
        "options": OPTIONS,
        **extra,
    }


def test_course_carousel_sources():
    site()
    computer = subject("Computer", "computer")
    algebra = course("Algebra", "algebra", featured=True)
    course("Python", "python", subject=computer)
    course("Hidden", "hidden", publish=False, featured=True)
    block = CourseCarouselBlock()
    featured = api(block, carousel())
    check_against_schema(featured, "CourseCarouselBlock")
    assert [c["slug"] for c in featured["cards"]] == ["algebra"]
    assert featured["see_all_href"] == "/courses"
    by_subject = api(block, carousel(source="subject", subject=computer.pk))
    assert [c["slug"] for c in by_subject["cards"]] == ["python"]
    assert by_subject["see_all_href"] == "/subjects/computer"
    manual = api(block, carousel(source="manual", courses=[algebra.pk], see_all=False))
    assert manual["courses"] == ["algebra"] and manual["see_all_href"] is None
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(carousel(source="subject")))


def test_path_showcase_shows_live_paths_with_courses():
    site()
    algebra = course("Algebra", "algebra")
    en = Locale.objects.get(language_code="en")
    path = LearningPath(title="Start", slug="start", locale=en)
    path.items = [PathItem(course=algebra, locale=en)]
    path.save()
    path.save_revision().publish()
    block = PathShowcaseBlock()
    data = api(block, {"heading": "", "variant": "stepper", "paths": [path.pk], "options": OPTIONS})
    check_against_schema(data, "PathShowcaseBlock")
    assert data["paths"][0]["slug"] == "start"
    assert [c["slug"] for c in data["paths"][0]["courses"]] == ["algebra"]


def test_listing_blocks_are_for_pages_not_lessons():
    assert "course_carousel" in PageBodyBlock.base_blocks
    assert "course_carousel" not in LessonBodyBlock.base_blocks
    assert "path_showcase" not in LessonBodyBlock.base_blocks
    assert {"code", "math", "table", "tabs", "figure", "downloads"} <= set(
        LessonBodyBlock.base_blocks
    )
    with pytest.raises(StreamBlockValidationError):
        LessonBodyBlock().clean(LessonBodyBlock().to_python([{"type": "hero", "value": {}}]))
