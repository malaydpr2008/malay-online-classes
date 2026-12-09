"""`PreviewPayload` (slice 018d US3, contracts/api.md § 3): one key per kind, discriminated by
`kind`. Kept apart from `cms.serializers` because it nests the course, Q&A and blog shapes."""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import PolymorphicProxySerializer
from rest_framework import serializers

from blog.serializers import ArticleDetailSerializer
from courses.serializers import (
    CatalogSerializer,
    CourseDetailSerializer,
    LessonDetailSerializer,
    MasterclassSerializer,
)
from qa.serializers import QuestionDetailSerializer, QuestionListSerializer

from .serializers import CmsPageSerializer, PageBodyField


class CatalogPreviewSerializer(CatalogSerializer):
    title = serializers.CharField()
    intro = PageBodyField()


class AnswersPreviewSerializer(QuestionListSerializer):
    title = serializers.CharField()
    intro = PageBodyField()


def _variant(kind: str, key: str, nested: serializers.Serializer) -> type[serializers.Serializer]:
    name = "".join(part.title() for part in kind.split("_"))
    fields: dict[str, Any] = {"kind": serializers.ChoiceField(choices=[kind]), key: nested}
    return type(f"{name}PreviewSerializer", (serializers.Serializer,), fields)


VARIANTS: dict[str, tuple[str, type[serializers.Serializer]]] = {
    "page": ("page", CmsPageSerializer),
    "courses_index": ("catalog", CatalogPreviewSerializer),
    "course": ("course", CourseDetailSerializer),
    "masterclass": ("masterclass", MasterclassSerializer),
    "lesson": ("lesson", LessonDetailSerializer),
    "answers_index": ("answers", AnswersPreviewSerializer),
    "question": ("question", QuestionDetailSerializer),
    "article": ("article", ArticleDetailSerializer),
}

SERIALIZERS: dict[str, type[serializers.Serializer]] = {
    kind: _variant(kind, key, model()) for kind, (key, model) in VARIANTS.items()
}

PreviewPayloadSerializer = PolymorphicProxySerializer(
    component_name="PreviewPayload",
    serializers=dict[str, serializers.Serializer | type[serializers.Serializer]](SERIALIZERS),
    resource_type_field_name="kind",
)


def serialize(payload: dict[str, Any]) -> dict[str, Any]:
    return dict(SERIALIZERS[payload["kind"]](payload).data)
