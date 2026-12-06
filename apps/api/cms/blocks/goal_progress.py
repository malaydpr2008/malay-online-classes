"""#25 Impact / goal progress (slice 009, research R11).

Editors enter whole rupees; the API sends paise (money is paise in every API), the percentage
(floor, may pass 100) and whether the goal is reached. The web only formats.
"""

from __future__ import annotations

from typing import Any

from wagtail import blocks

from .common import LibraryBlock, card_style_block

GOAL_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "target_paise": {"type": "integer"},
        "current_paise": {"type": "integer"},
        "percent": {"type": "integer"},
        "reached": {"type": "boolean"},
    },
    "required": ["title", "description", "target_paise", "current_paise", "percent", "reached"],
}


class GoalBlock(blocks.StructBlock):
    title = blocks.CharBlock(max_length=80)
    description = blocks.TextBlock(required=False, default="", max_length=200)
    target = blocks.IntegerBlock(min_value=1, help_text="Target in whole rupees")
    current = blocks.IntegerBlock(min_value=0, default=0, help_text="Raised so far, in rupees")

    class Meta:
        label = "Goal"


def goal_payload(goal: Any) -> dict[str, Any]:
    target = int(goal.get("target") or 0)
    current = int(goal.get("current") or 0)
    percent = (current * 100) // target if target > 0 else 0
    return {
        "title": goal.get("title") or "",
        "description": goal.get("description") or "",
        "target_paise": target * 100,
        "current_paise": current * 100,
        "percent": percent,
        "reached": target > 0 and current >= target,
    }


class GoalProgressBlock(LibraryBlock):
    api_component = "GoalProgressBlock"
    api_fields = {"goals": {"type": "array", "items": GOAL_SCHEMA}}

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    goals = blocks.ListBlock(GoalBlock(), min_num=1, max_num=4)

    card_style = card_style_block()

    class Meta:
        icon = "pick"
        label = "Impact / goal progress"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        data = super().get_api_representation(value, context)
        data["goals"] = [goal_payload(goal) for goal in value.get("goals") or []]
        return data
