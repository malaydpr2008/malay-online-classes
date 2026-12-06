"""Slice 018b (research R7): the admin explains every choice it offers. A new page type or block
without its help fails here."""

from pathlib import Path

import pytest
from django.apps import apps
from wagtail import blocks
from wagtail.fields import StreamField
from wagtail.models import Page, get_page_models

from accounts import roles
from cms.blocks.help import BLOCK_HELP, NO_HELP
from cms.blocks.streams import LibraryStreamBlock
from cms.blocks.tabs import TabContentBlock
from cms.tests.factories import staff_client


@pytest.mark.parametrize(
    "model", [m for m in get_page_models() if m is not Page], ids=lambda m: m._meta.label
)
def test_every_page_type_says_what_it_is_for(model):
    """US5: shown under each type in "Add child page"."""
    description = str(getattr(model, "page_description", "") or "").strip()
    assert description, f"{model._meta.label} has no page_description"
    assert len(description) <= 120


def library_streams() -> dict[str, blocks.StreamBlock]:
    """Every stream an editor chooses blocks in (page, article, lesson and course bodies, saved
    blocks, Section columns, Columns, Tabs panels), at any depth. Inner lists such as course
    outcomes or nav links are not block-library choices."""
    found: dict[str, blocks.StreamBlock] = {}

    def walk(block: blocks.Block, where: str) -> None:
        if isinstance(block, blocks.StreamBlock):
            if isinstance(block, LibraryStreamBlock | TabContentBlock):
                found.setdefault(f"{type(block).__name__}", block)
            for name, child in block.child_blocks.items():
                walk(child, f"{where}>{name}")
        elif isinstance(block, blocks.StructBlock):
            for name, child in block.child_blocks.items():
                walk(child, f"{where}.{name}")
        elif isinstance(block, blocks.ListBlock):
            walk(block.child_block, where)

    for model in apps.get_models():
        for field in model._meta.get_fields():
            if isinstance(field, StreamField):
                walk(field.stream_block, model._meta.label)
    return found


STREAMS = library_streams()
CHOICES = sorted({name for stream in STREAMS.values() for name in stream.child_blocks})
PICTURES = Path(__file__).resolve().parents[1] / "static" / "cms" / "block-previews"


def test_every_kind_of_body_is_covered():
    assert {
        "PageBodyBlock",
        "ArticleBodyBlock",
        "LessonBodyBlock",
        "CourseAboutBlock",
        "SectionContentBlock",
        "ArticleSectionContentBlock",
        "SavedContentBlock",
        "ColumnContentBlock",
        "TabContentBlock",
    } <= set(STREAMS)


@pytest.mark.parametrize("name", [n for n in CHOICES if n not in NO_HELP])
def test_every_block_explains_itself_with_words_and_a_picture(name):
    """US3: a sentence and a picture for every block in every picker (FR-013, FR-014)."""
    sentence = BLOCK_HELP.get(name, "")
    assert sentence.strip(), f"add a sentence for {name!r} to cms/blocks/help.py"
    assert len(sentence) <= 120
    assert (PICTURES / f"{name}.jpg").is_file(), f"run `just block-shots`: {name}.jpg is missing"
    for stream in STREAMS.values():
        child = stream.child_blocks.get(name)
        if child is not None:
            assert child.get_description() == sentence
            assert child.is_previewable


def test_the_help_has_no_stale_entries():
    assert set(BLOCK_HELP) <= set(CHOICES)
    assert set(CHOICES) >= NO_HELP  # the allow-list names real children only
    pictures = {path.stem for path in PICTURES.glob("*.jpg")}
    assert pictures <= set(BLOCK_HELP), f"pictures of no block: {pictures - set(BLOCK_HELP)}"


@pytest.mark.django_db
def test_the_preview_shows_the_picture():
    """What the picker's preview frame loads: the picture, with the sentence as its text."""
    client = staff_client("picker@x.com", roles.CONTENT_EDITOR)
    hero = STREAMS["PageBodyBlock"].child_blocks["hero"]
    response = client.get("/cms-admin/block-preview/", {"id": hero.definition_prefix})
    assert response.status_code == 200
    html = response.content.decode()
    assert 'src="/static/cms/block-previews/hero.jpg"' in html
    assert f'alt="{BLOCK_HELP["hero"]}"' in html
