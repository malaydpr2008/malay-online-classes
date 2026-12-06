"""Saved blocks #39 (slice 018a US3, FR-010 to FR-018, research R1-R3, R5, R10)."""

from __future__ import annotations

from typing import Any, cast

import pytest
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.db import connection
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.utils import translation
from wagtail.blocks import StructBlockValidationError
from wagtail.fields import StreamField
from wagtail.models import Locale, ReferenceIndex, WorkflowContentType

from cms.blocks import ArticleBodyBlock, PageBodyBlock, SavedContentBlock
from cms.models import SAVED_PREVIEW_CACHE_PREFIX, SavedBlock, StandardPage
from cms.preview import previewing

from .factories import OPTIONS, build_site, staff_client

pytestmark = pytest.mark.django_db
RESOLVE = "/api/v1/cms/pages/resolve/"


# ── builders ────────────────────────────────────────────────────────────────────────────


def banner(title: str) -> dict[str, Any]:
    return {
        "type": "cta_banner",
        "value": {"title": title, "body": "", "buttons": [], "options": OPTIONS},
    }


def section(*columns: list[dict[str, Any]], layout: str = "1-1") -> dict[str, Any]:
    return {
        "type": "section",
        "value": {
            "heading": {"eyebrow": "", "title": "", "subtitle": "", "align": "start"},
            "layout": layout,
            "align": "start",
            "background": {"image": None, "alt": "", "decorative": False},
            "columns": [{"blocks": list(blocks)} for blocks in columns],
            "options": OPTIONS,
        },
    }


def placement(saved: SavedBlock) -> dict[str, Any]:
    return {"type": "saved_block", "value": saved.pk}


def english() -> Locale:
    return Locale.objects.get(language_code="en")


def saved(name: str = "Promo", content: dict[str, Any] | None = None, *, live: bool = True):
    block = SavedBlock(
        name=name, locale=english(), content=[content or banner("Join today")], live=False
    )
    block.save()
    revision = block.save_revision()
    if live:
        revision.publish()
    block.refresh_from_db()
    return block


@pytest.fixture(autouse=True)
def _site() -> None:
    build_site()


def page_with(*body: dict[str, Any], slug: str = "landing") -> StandardPage:
    parent = StandardPage.objects.get(slug="about").get_parent()
    page = StandardPage(title=slug.title(), slug=slug, body=list(body))
    parent.add_child(instance=page)
    page.save_revision().publish()
    return page


def body(client, path: str = "/landing", locale: str = "en") -> list[dict[str, Any]]:
    response = client.get(RESOLVE, {"path": path, "locale": locale})
    assert response.status_code == 200, response.content
    return response.json()["body"]


def translate(block: SavedBlock, title: str, *, live: bool = True) -> SavedBlock:
    hindi = block.copy_for_translation(Locale.objects.get(language_code="hi"))
    hindi.content = [banner(title)]
    hindi.save()
    revision = hindi.save_revision()
    if live:
        revision.publish()
    return hindi


# ── the block sets ──────────────────────────────────────────────────────────────────────


def test_placements_go_in_pages_articles_and_section_columns_not_in_saved_blocks():
    assert "saved_block" in PageBodyBlock.base_blocks
    assert "saved_block" in ArticleBodyBlock.base_blocks
    for body_block in (PageBodyBlock, ArticleBodyBlock):
        column = body_block.base_blocks["section"].child_blocks["columns"].child_block
        assert "saved_block" in column.child_blocks["blocks"].child_blocks
    assert not {"hero", "announcement", "continue_learning", "saved_block"} & set(
        SavedContentBlock.base_blocks
    )
    assert "section" in SavedContentBlock.base_blocks


def test_a_saved_block_holds_exactly_one_block():
    stream = cast(StreamField, SavedBlock._meta.get_field("content")).stream_block
    assert (stream.meta.min_num, stream.meta.max_num) == (1, 1)


# ── resolution ──────────────────────────────────────────────────────────────────────────


def test_a_placement_shows_the_block_its_saved_block_holds(client):
    promo = saved()
    page_with(placement(promo))
    [shown] = body(client)
    assert shown["type"] == "cta_banner"
    assert shown["value"]["title"] == "Join today"
    assert "saved_block" not in str(body(client))


def test_one_edit_reaches_every_placement(client):
    promo = saved()
    page_with(placement(promo), slug="one")
    page_with(section([placement(promo)], []), slug="two")
    promo.content = [banner("New offer")]
    promo.save_revision().publish()
    assert body(client, "/one")[0]["value"]["title"] == "New offer"
    column = body(client, "/two")[0]["value"]["columns"][0]["blocks"]
    assert column[0]["value"]["title"] == "New offer"


def test_readers_see_the_live_version_and_previews_the_latest():
    promo = saved()
    promo.content = [banner("Draft words")]
    promo.save_revision()  # not published
    page = page_with(placement(promo))
    stream = page._meta.get_field("body").stream_block
    assert stream.get_api_representation(page.body)[0]["value"]["title"] == "Join today"
    with previewing():
        latest = stream.get_api_representation(page.body)
    assert latest[0]["value"]["title"] == "Draft words"


def test_unpublished_or_deleted_saved_blocks_leave_nothing(client):
    promo = saved()
    page_with(placement(promo))
    promo.unpublish()
    assert body(client) == []
    never = saved("Draft only", live=False)
    page = StandardPage.objects.get(slug="landing")
    page.body = [placement(never)]
    page.save_revision().publish()
    assert body(client) == []


def test_hindi_readers_get_hindi_then_english(client):
    promo = saved()
    hindi = translate(promo, "आज ही जुड़ें")
    page_with(placement(promo))
    assert body(client, locale="hi")[0]["value"]["title"] == "आज ही जुड़ें"
    hindi.unpublish()
    assert body(client, locale="hi")[0]["value"]["title"] == "Join today"


def test_a_saved_section_never_lands_in_a_section_column(client):
    band = saved("Band", section([banner("Inside")], []))
    page_with(placement(band), section([placement(band)], [banner("Kept")]))
    shown = body(client)
    assert shown[0]["type"] == "section"  # at the top level it shows
    columns = shown[1]["value"]["columns"]
    assert columns[0]["blocks"] == []
    assert columns[1]["blocks"][0]["value"]["title"] == "Kept"


def test_section_clean_refuses_a_saved_section_in_a_column():
    band = saved("Band", section([banner("Inside")], []))
    block = PageBodyBlock.base_blocks["section"]
    value = block.to_python(section([placement(band)], [])["value"])
    with pytest.raises(StructBlockValidationError) as refused:
        block.clean(value)
    assert "sections can't go inside a section" in str(refused.value.block_errors["columns"])


def test_a_saved_section_resolves_the_saved_blocks_in_its_columns(client):
    promo = saved()
    band = saved("Band", section([placement(promo)], []))
    page_with(placement(band))
    column = body(client)[0]["value"]["columns"][0]["blocks"]
    assert column[0]["value"]["title"] == "Join today"


def test_placements_cost_the_same_queries_however_many(client):
    promos = [saved(f"Promo {n}") for n in range(10)]
    page_with(placement(promos[0]), section([placement(promos[1])], []), slug="few")
    page_with(
        *[placement(p) for p in promos[:5]],
        section([placement(p) for p in promos[5:]], []),
        slug="many",
    )
    body(client, "/few")
    body(client, "/many")  # warm caches alike
    with CaptureQueriesContext(connection) as few:
        assert len(body(client, "/few")) == 2
    with CaptureQueriesContext(connection) as many:
        assert len(body(client, "/many")) == 6
    assert len(many) == len(few)


def test_loading_saved_blocks_is_one_query():
    from cms.blocks.saved import load_saved_blocks

    promos = {saved(f"Promo {n}").pk for n in range(3)}
    with translation.override("hi"), CaptureQueriesContext(connection) as captured:
        assert set(load_saved_blocks(promos)) == promos  # Hindi missing: English versions
    assert len(captured) == 1


def test_the_schema_never_shows_a_placement():
    from cms.schema import stream_schema

    assert "saved_block" not in str(stream_schema(PageBodyBlock(), {}))


# ── review, permissions, menu ───────────────────────────────────────────────────────────


def test_saved_blocks_go_through_review_before_publishing():
    link_row = WorkflowContentType.objects.get(
        content_type=ContentType.objects.get_for_model(SavedBlock)
    )
    assert link_row.workflow.name == "Review before publishing"
    assert saved(live=False).get_workflow() == link_row.workflow


@pytest.mark.parametrize(
    ("role", "allowed", "refused"),
    [
        ("Admin", {"add", "change", "delete", "publish", "lock", "view"}, set()),
        ("Content Editor", {"add", "change", "view"}, {"delete", "publish"}),
        ("Reviewer", {"change", "publish", "view"}, {"add", "delete"}),
        ("Writer", {"view"}, {"add", "change", "publish"}),
    ],
)
def test_role_permissions(role, allowed, refused):
    codenames = set(
        Group.objects.get(name=role)
        .permissions.filter(content_type__app_label="cms", codename__endswith="_savedblock")
        .values_list("codename", flat=True)
    )
    assert {f"{action}_savedblock" for action in allowed} <= codenames
    assert not {f"{action}_savedblock" for action in refused} & codenames


def test_editors_find_saved_blocks_in_the_admin():
    editor = staff_client("editor@example.com", "Content Editor")
    assert editor.get("/cms-admin/snippets/cms/savedblock/").status_code == 200
    assert editor.get("/cms-admin/snippets/cms/savedblock/add/").status_code == 200


# ── usage, revalidation, preview ────────────────────────────────────────────────────────


def test_the_reference_index_lists_every_placement():
    promo = saved()
    one = page_with(placement(promo), slug="one")
    two = page_with(section([], [placement(promo)]), slug="two")
    for page in (one, two):
        ReferenceIndex.create_or_update_for_object(page)
    using = {ref.object_id for ref in ReferenceIndex.get_references_to(promo)}
    assert {str(one.pk), str(two.pk)} <= using


def test_publish_unpublish_and_delete_refetch_the_website(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr("cms.revalidate.schedule", lambda: calls.append("x"))
    promo = saved()
    assert calls
    calls.clear()
    promo.unpublish()
    assert calls
    calls.clear()
    promo.delete()
    assert calls


def test_preview_hands_the_form_block_to_the_website(client):
    promo = saved()
    promo.content = [banner("Unsaved words")]
    response = promo.serve_preview(RequestFactory().get("/"), "")
    assert response.status_code == 302
    assert response["Location"].startswith("/cms-preview/saved-block?token=")
    token = response["Location"].split("token=")[1]
    data = client.get("/api/v1/cms/saved-block-preview/", {"token": token})
    assert data.status_code == 200
    assert data["Cache-Control"] == "no-store"
    payload = data.json()
    assert payload["language"] == "en"
    assert payload["name"] == "Promo"
    assert payload["body"][0]["value"]["title"] == "Unsaved words"


def test_hindi_preview_goes_to_the_hindi_route():
    hindi = translate(saved(), "आज")
    response = hindi.serve_preview(RequestFactory().get("/"), "")
    assert response["Location"].startswith("/hi/cms-preview/saved-block?token=")


def test_unknown_or_expired_preview_tokens_are_404(client):
    assert client.get("/api/v1/cms/saved-block-preview/", {"token": "nope"}).status_code == 404
    response = saved().serve_preview(RequestFactory().get("/"), "")
    cache.delete(f"{SAVED_PREVIEW_CACHE_PREFIX}{response['Location'].split('token=')[1]}")
    expired = client.get(
        response["Location"]
        .replace("/cms-preview/", "/api/v1/cms/")
        .replace("saved-block?", "saved-block-preview/?")
    )
    assert expired.status_code == 404
