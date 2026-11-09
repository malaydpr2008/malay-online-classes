"""Video API shapes (specs/004-video-pipeline/contracts/videos-api.md)."""

from __future__ import annotations

from django.conf import settings
from rest_framework import serializers

from cms.serializers import NullableImageField

from .models import Provider, Status


class MarkerSerializer(serializers.Serializer):
    time = serializers.IntegerField(min_value=0, help_text="Seconds from the start")
    label = serializers.CharField()  # type: ignore[assignment]


class CaptionTrackSerializer(serializers.Serializer):
    language = serializers.CharField()
    label = serializers.CharField(help_text="Language name in the requested locale")  # type: ignore[assignment]
    src = serializers.CharField()


class CueSerializer(serializers.Serializer):
    start = serializers.FloatField()
    end = serializers.FloatField()
    text = serializers.CharField()


class TranscriptSerializer(serializers.Serializer):
    language = serializers.CharField()
    fallback = serializers.BooleanField(help_text="True when shown in another language")
    kind = serializers.ChoiceField(choices=[("timed", "Timed"), ("plain", "Plain")])
    cues = CueSerializer(many=True)
    text = serializers.CharField(allow_null=True)


class PlayableSerializer(serializers.Serializer):
    provider = serializers.ChoiceField(choices=[Provider.SELF, Provider.YOUTUBE])
    title = serializers.CharField()
    duration_seconds = serializers.FloatField(allow_null=True)
    aspect_ratio = serializers.FloatField()
    has_audio = serializers.BooleanField()
    poster = NullableImageField(allow_null=True)
    hls_url = serializers.CharField(allow_null=True)
    thumbnails_url = serializers.CharField(allow_null=True)
    youtube_id = serializers.CharField(allow_null=True)
    embed_url = serializers.CharField(
        help_text="Locale-free path of the embed page (VideoObject embedUrl, slice 008)"
    )
    captions = CaptionTrackSerializer(many=True)
    markers = MarkerSerializer(many=True)
    transcript = TranscriptSerializer(allow_null=True)


# ---- staff ------------------------------------------------------------------------------------
class UploadTicketRequestSerializer(serializers.Serializer):
    filename = serializers.CharField(max_length=255)
    size = serializers.IntegerField(min_value=1)
    type = serializers.CharField(max_length=100, allow_blank=True, required=False, default="")


class UploadTicketSerializer(serializers.Serializer):
    ticket = serializers.CharField()
    endpoint = serializers.CharField()
    chunk_size = serializers.IntegerField()
    max_size = serializers.IntegerField()
    expires_at = serializers.DateTimeField()


class VideoStatusSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    status = serializers.ChoiceField(choices=Status.choices)
    progress = serializers.IntegerField()
    error = serializers.CharField(allow_blank=True)
    duration_seconds = serializers.FloatField(allow_null=True)
    poster = NullableImageField(allow_null=True)
    renditions = serializers.ListField(child=serializers.DictField())
    duplicate_of = serializers.IntegerField(allow_null=True)
    updated_at = serializers.DateTimeField()


class YouTubeVideoRequestSerializer(serializers.Serializer):
    url = serializers.URLField(max_length=300)
    title = serializers.CharField(max_length=200)
    duration_seconds = serializers.FloatField(min_value=1)


class YouTubeVideoSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    status = serializers.ChoiceField(choices=Status.choices)
    youtube_id = serializers.CharField()


def max_upload_bytes() -> int:
    return int(settings.VIDEO_MAX_BYTES)
