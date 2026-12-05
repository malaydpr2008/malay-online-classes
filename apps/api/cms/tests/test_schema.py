"""Research R3: block definitions → OpenAPI components."""

import pytest
from wagtail import blocks

from cms.blocks import PageBodyBlock
from cms.schema import PAGE_BODY_COMPONENT, UnsupportedBlock, block_schema, page_body_components


def test_every_library_block_is_a_named_component_in_the_body_union():
    components = page_body_components()
    union = components[PAGE_BODY_COMPONENT]["oneOf"]
    types = [item["properties"]["type"]["enum"][0] for item in union]
    # saved-block placements never reach clients: the API replaces them (slice 018a R1)
    shown = [
        n for n, b in PageBodyBlock.base_blocks.items() if not getattr(b, "api_transparent", False)
    ]
    assert types == shown
    for item in union:
        assert item["required"] == ["type", "id", "value"]
        assert item["properties"]["value"]["$ref"].startswith("#/components/schemas/")


def test_struct_list_choice_and_shared_shapes():
    components = page_body_components()
    hero = components["HeroBlock"]
    assert hero["properties"]["variant"]["enum"] == ["centered", "split-image", "gradient-mesh"]
    assert hero["properties"]["options"] == {"$ref": "#/components/schemas/CommonOptions"}
    # optional buttons/images are nullable, required fields are listed
    assert {"type": "null"} in hero["properties"]["primary_cta"]["oneOf"]
    assert {"type": "null"} in hero["properties"]["image"]["oneOf"]
    assert "title" in hero["required"]
    grid = components["FeatureGridBlock"]["properties"]["items"]
    assert grid["type"] == "array" and grid["maxItems"] == 12
    assert components["Link"]["required"] == ["label", "href", "external"]
    assert set(components["Image"]["required"]) == {"src", "width", "height", "alt", "sources"}
    # buttons in a CTA banner are required (non-null) items
    assert components["CtaBannerBlock"]["properties"]["buttons"]["items"] == {
        "$ref": "#/components/schemas/Cta"
    }


def test_unsupported_blocks_fail_loudly():
    with pytest.raises(UnsupportedBlock):
        block_schema(blocks.PageChooserBlock(), {})
