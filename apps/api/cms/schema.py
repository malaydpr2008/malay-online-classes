"""Wagtail block definitions → JSON Schema components in the OpenAPI document (research R3).

The web block registry is typed from these components (`components["schemas"]["HeroBlock"]` …),
so block shapes have one source of truth: the block classes in `cms/blocks/`.
"""

from __future__ import annotations

from typing import Any

from wagtail import blocks

from .blocks.common import Schema, nullable, ref

PAGE_BODY_COMPONENT = "PageBodyBlock"


class UnsupportedBlock(TypeError):
    pass


def block_schema(block: blocks.Block, components: dict[str, Schema]) -> Schema:
    """Schema for a block's API value; named block classes become `$ref` components."""
    name = getattr(type(block), "api_component", "") or ""
    if name:
        if name not in components:
            components[name] = {}  # placeholder: allows recursive references
            components[name] = _build(block, components)
        schema = ref(name)
    else:
        schema = _build(block, components)
    # optional links/images/buttons are `null` in the API when left empty
    return nullable(schema) if getattr(block, "optional", False) else schema


def _string_enum(block: blocks.ChoiceBlock) -> Schema:
    values = [str(choice[0]) for choice in block.field.choices if choice[0] != ""]
    return {"type": "string", "enum": values if block.required else [*values, ""]}


def _build(block: blocks.Block, components: dict[str, Schema]) -> Schema:
    custom = getattr(type(block), "api_schema", None)
    if custom is not None:
        return custom(components)
    if isinstance(block, blocks.StreamBlock):
        return stream_schema(block, components)
    if isinstance(block, blocks.ListBlock):
        schema: Schema = {"type": "array", "items": block_schema(block.child_block, components)}
        if block.meta.min_num is not None:
            schema["minItems"] = block.meta.min_num
        if block.meta.max_num is not None:
            schema["maxItems"] = block.meta.max_num
        return schema
    if isinstance(block, blocks.StructBlock):
        overrides: dict[str, Schema] = getattr(type(block), "api_fields", {}) or {}
        properties = {
            child_name: overrides.get(child_name) or block_schema(child, components)
            for child_name, child in block.child_blocks.items()
        }
        for extra, schema in overrides.items():  # computed fields that have no child block
            properties.setdefault(extra, schema)
        return {"type": "object", "properties": properties, "required": list(properties)}
    if isinstance(block, blocks.ChoiceBlock):
        return _string_enum(block)
    if isinstance(block, blocks.BooleanBlock):
        return {"type": "boolean"}
    if isinstance(block, blocks.IntegerBlock):
        return {"type": "integer"} if block.required else {"type": ["integer", "null"]}
    if isinstance(block, blocks.DateBlock):
        return {"type": ["string", "null"], "format": "date"}
    if isinstance(block, blocks.RichTextBlock):
        return {"type": "string", "description": "Sanitised HTML"}
    if isinstance(block, blocks.FieldBlock) and isinstance(
        block,
        (blocks.CharBlock, blocks.TextBlock, blocks.URLBlock, blocks.EmailBlock, blocks.RegexBlock),
    ):
        return {"type": "string"}
    raise UnsupportedBlock(
        f"No API schema for {type(block).__name__}: give the enclosing block an `api_schema()` "
        "or an `api_fields` entry (cms/schema.py)."
    )


def stream_schema(block: blocks.StreamBlock, components: dict[str, Schema]) -> Schema:
    items = [
        {
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": [child_name]},
                "id": {"type": "string"},
                "value": block_schema(child, components),
            },
            "required": ["type", "id", "value"],
        }
        for child_name, child in block.child_blocks.items()
        # placements the API replaces with the block they hold (saved blocks, slice 018a R1)
        if not getattr(child, "api_transparent", False)
    ]
    return {"type": "array", "items": {"oneOf": items}}


def page_body_components() -> dict[str, Schema]:
    """`PageBodyBlock`, `LessonBodyBlock`, `CourseAboutBlock`: one item of each stream."""
    from .blocks import BODY_COMPONENTS

    components: dict[str, Schema] = {}
    for name, stream_class in BODY_COMPONENTS.items():
        components[name] = stream_schema(stream_class(), components)["items"]
    return components


def only_public_api(endpoints: list[tuple[Any, ...]], **kwargs: Any) -> list[tuple[Any, ...]]:
    """drf-spectacular hook: document `/api/` only, not admin-internal DRF views."""
    return [endpoint for endpoint in endpoints if endpoint[0].startswith("/api/")]


def postprocess_schema(
    result: dict[str, Any], generator: Any, request: Any, public: bool
) -> dict[str, Any]:
    """drf-spectacular hook: add the block components (referenced as `PageBodyBlock`)."""
    schemas = result.setdefault("components", {}).setdefault("schemas", {})
    for name, schema in sorted(page_body_components().items()):
        schemas.setdefault(name, schema)
    return result
