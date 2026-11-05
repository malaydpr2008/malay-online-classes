"""API shapes (contracts/engagement-api.md). Comments are built as allow-listed dicts in
`selectors.py`, so nothing private can reach a response by accident."""

from __future__ import annotations

from rest_framework import serializers


class EngagementSummarySerializer(serializers.Serializer):
    like_count = serializers.IntegerField(
        allow_null=True, help_text="Null below the site's threshold, for everyone"
    )
    liked = serializers.BooleanField()
    comment_count = serializers.IntegerField()
    comments_open = serializers.BooleanField()
    can_moderate = serializers.BooleanField()


class LikeStateSerializer(serializers.Serializer):
    like_count = serializers.IntegerField(allow_null=True)
    liked = serializers.BooleanField()


class EngagementErrorSerializer(serializers.Serializer):
    code = serializers.CharField()
    detail = serializers.CharField()
