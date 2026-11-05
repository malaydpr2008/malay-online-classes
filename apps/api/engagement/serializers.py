"""API shapes (contracts/engagement-api.md). Comments are built as allow-listed dicts in
`selectors.py`, so nothing private can reach a response by accident."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import MAX_NOTE, MAX_TEXT, Report


class EngagementSummarySerializer(serializers.Serializer):
    like_count = serializers.IntegerField(
        allow_null=True, help_text="Null below the site's threshold, for everyone"
    )
    liked = serializers.BooleanField()
    comment_count = serializers.IntegerField()
    comments_open = serializers.BooleanField()
    can_moderate = serializers.BooleanField()
    your_name = serializers.CharField(
        allow_null=True, help_text="How the signed-in viewer appears on comments; null = no name"
    )


class LikeStateSerializer(serializers.Serializer):
    like_count = serializers.IntegerField(allow_null=True)
    liked = serializers.BooleanField()


class EngagementErrorSerializer(serializers.Serializer):
    code = serializers.CharField()
    detail = serializers.CharField()


class CommentAuthorSerializer(serializers.Serializer):
    name = serializers.CharField(allow_null=True, help_text="Null: show the word for a learner")
    is_instructor = serializers.BooleanField()


class CommentViewerSerializer(serializers.Serializer):
    mine = serializers.BooleanField()
    can_edit = serializers.BooleanField()
    editable_until = serializers.DateTimeField(allow_null=True)
    can_delete = serializers.BooleanField()
    can_report = serializers.BooleanField()
    reported = serializers.BooleanField()
    can_moderate = serializers.BooleanField()


@extend_schema_field({"type": "array", "items": {"$ref": "#/components/schemas/Comment"}})
class CommentRepliesField(serializers.ListField):
    pass


class CommentSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    parent = serializers.IntegerField(allow_null=True)  # type: ignore[assignment]
    status = serializers.ChoiceField(
        choices=["visible", "held", "hidden", "placeholder_deleted", "placeholder_removed"]
    )
    text = serializers.CharField(allow_null=True)
    author = CommentAuthorSerializer(allow_null=True)
    created_at = serializers.DateTimeField()
    edited = serializers.BooleanField()
    is_pinned = serializers.BooleanField()
    is_instructor_answer = serializers.BooleanField()
    reply_count = serializers.IntegerField()
    replies = CommentRepliesField()
    viewer = CommentViewerSerializer()


class CommentPageSerializer(serializers.Serializer):
    next = serializers.CharField(allow_null=True)
    pinned = CommentSerializer(allow_null=True)
    results = CommentSerializer(many=True)


class ReplyPageSerializer(serializers.Serializer):
    next = serializers.CharField(allow_null=True)
    results = CommentSerializer(many=True)


class CursorQuerySerializer(serializers.Serializer):
    cursor = serializers.CharField(required=False)


class CommentCreateSerializer(serializers.Serializer):
    # the length is checked after cleaning (services.clean_text), so its error has one shape
    text = serializers.CharField(trim_whitespace=False, allow_blank=True, help_text=f"1-{MAX_TEXT}")
    parent = serializers.IntegerField(required=False, allow_null=True)  # type: ignore[assignment]


class CommentReportSerializer(serializers.Serializer):
    reason = serializers.ChoiceField(choices=Report.Reason.choices)
    note = serializers.CharField(required=False, allow_blank=True, max_length=MAX_NOTE)


class ReportedSerializer(serializers.Serializer):
    reported = serializers.BooleanField()


class CommentEditSerializer(serializers.Serializer):
    text = serializers.CharField(trim_whitespace=False, allow_blank=True)
