"""Response shapes for the health API (contracts/health.openapi.yaml). Used for the OpenAPI schema."""

from rest_framework import serializers


class CheckResultSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["ok", "fail"])
    latency_ms = serializers.IntegerField(min_value=0)
    detail = serializers.CharField(
        required=False, help_text="Error detail; present only in DEBUG or for staff requests."
    )


class HealthChecksSerializer(serializers.Serializer):
    database = CheckResultSerializer()
    cache = CheckResultSerializer()
    worker = CheckResultSerializer()


class ServiceStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["ok", "degraded", "down"])
    version = serializers.CharField()
    time = serializers.DateTimeField()
    checks = HealthChecksSerializer()


class LivenessSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["ok"])
