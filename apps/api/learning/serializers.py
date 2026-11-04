"""OpenAPI shapes of the progress API (specs/005-learner-progress/contracts/progress-api.md)."""

from __future__ import annotations

from rest_framework import serializers


class ReportSerializer(serializers.Serializer):
    position = serializers.IntegerField(
        min_value=0, help_text="Video: seconds. Article: reading depth 0-100"
    )
    percent = serializers.IntegerField(min_value=0, max_value=100)


class LessonStateSerializer(serializers.Serializer):
    lesson_key = serializers.UUIDField()
    position = serializers.IntegerField()
    percent = serializers.IntegerField()
    completed_at = serializers.DateTimeField(allow_null=True)
    last_touched_at = serializers.DateTimeField()


class ResumeLessonSerializer(serializers.Serializer):
    key = serializers.UUIDField()
    title = serializers.CharField()
    path = serializers.CharField()


class CourseProgressSummarySerializer(serializers.Serializer):
    course_key = serializers.UUIDField()
    completed = serializers.IntegerField()
    total = serializers.IntegerField()
    percent = serializers.IntegerField()
    status = serializers.ChoiceField(choices=["not_started", "in_progress", "completed"])
    last_touched_at = serializers.DateTimeField(allow_null=True)
    resume = ResumeLessonSerializer(allow_null=True)


class CourseProgressDetailSerializer(CourseProgressSummarySerializer):
    lessons = LessonStateSerializer(many=True)
