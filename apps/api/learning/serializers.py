"""OpenAPI shapes of the progress API (specs/005-learner-progress/contracts/progress-api.md)."""

from __future__ import annotations

from rest_framework import serializers

from cms.serializers import LocaleQuerySerializer
from courses.serializers import CourseCardSerializer


class ReportSerializer(serializers.Serializer):
    position = serializers.IntegerField(
        min_value=0, help_text="Video: seconds. Article: reading depth 0-100"
    )
    percent = serializers.IntegerField(min_value=0, max_value=100)


class MergeEntrySerializer(serializers.Serializer):
    lesson_key = serializers.UUIDField()
    position = serializers.IntegerField(min_value=0)
    percent = serializers.IntegerField(min_value=0, max_value=100)
    completed_at = serializers.DateTimeField(allow_null=True)
    touched_at = serializers.DateTimeField()


class MergeRequestSerializer(serializers.Serializer):
    entries = MergeEntrySerializer(many=True, help_text="At most 500; bad entries are skipped")


class MergeResultSerializer(serializers.Serializer):
    merged = serializers.IntegerField()
    skipped = serializers.IntegerField()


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
    saved = serializers.BooleanField(help_text="This course is saved")
    saved_lessons = serializers.ListField(child=serializers.UUIDField())


class RingQuerySerializer(serializers.Serializer):
    keys = serializers.CharField(help_text="Course keys, comma separated, at most 48")


class LearningCourseSerializer(serializers.Serializer):
    course = CourseCardSerializer()
    progress = CourseProgressSummarySerializer()


class PageQuerySerializer(LocaleQuerySerializer):
    page = serializers.IntegerField(min_value=1, default=1)


class LearningCoursesQuerySerializer(PageQuerySerializer):
    status = serializers.ChoiceField(choices=["in_progress", "completed"])


class LearningCoursesPageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    next_page = serializers.IntegerField(allow_null=True)
    results = LearningCourseSerializer(many=True)


class PathStepProgressSerializer(serializers.Serializer):
    course_key = serializers.UUIDField()
    progress = CourseProgressSummarySerializer()


class ContinuePathSerializer(serializers.Serializer):
    key = serializers.UUIDField()
    path = serializers.CharField()


class LearningPathProgressSerializer(serializers.Serializer):
    key = serializers.UUIDField()
    title = serializers.CharField()
    path = serializers.CharField()
    courses = PathStepProgressSerializer(many=True)
    next_course = ContinuePathSerializer(allow_null=True, help_text="The first unfinished course")


class LearningPathsPageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    next_page = serializers.IntegerField(allow_null=True)
    results = LearningPathProgressSerializer(many=True)


class SavedStateSerializer(serializers.Serializer):
    saved = serializers.BooleanField()


class SavedLessonSerializer(serializers.Serializer):
    key = serializers.UUIDField()
    title = serializers.CharField()
    path = serializers.CharField()


class SavedItemSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=["course", "lesson"])
    key = serializers.UUIDField()
    saved_at = serializers.DateTimeField()
    course = CourseCardSerializer()
    lesson = SavedLessonSerializer(allow_null=True)


class SavedItemsPageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    next_page = serializers.IntegerField(allow_null=True)
    results = SavedItemSerializer(many=True)
