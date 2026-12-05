"""Slice 018a US2: card styles on grid blocks (FR-021); older content reads as elevated."""

import pytest

from cms.blocks import PageBodyBlock
from cms.schema import page_body_components

GRID_BLOCKS = {
    "feature_grid": "FeatureGridBlock",
    "testimonials": "TestimonialsBlock",
    "instructor_spotlight": "InstructorSpotlightBlock",
    "goal_progress": "GoalProgressBlock",
    "supporters_wall": "SupportersWallBlock",
}


@pytest.mark.parametrize(("name", "component"), GRID_BLOCKS.items())
def test_grid_blocks_offer_card_styles(name: str, component: str):
    block = PageBodyBlock().child_blocks[name]
    choice = block.child_blocks["card_style"]
    assert [c[0] for c in choice.field.choices] == ["elevated", "outlined", "plain"]
    assert choice.get_default() == "elevated"
    assert page_body_components()[component]["properties"]["card_style"]["enum"] == [
        "elevated",
        "outlined",
        "plain",
    ]
    assert list(block.child_blocks)[-1] == "options"


def test_stored_values_without_a_card_style_read_as_elevated():
    block = PageBodyBlock().child_blocks["supporters_wall"]
    value = block.to_python({"heading": "Thanks", "limit": 12})
    assert value["card_style"] == "elevated"
