"""Response shapes for the health API (contracts/health.openapi.yaml), used for the schema."""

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


class CheckSerializer(serializers.Serializer):
    """The public check of a printed paper (slice 026 research R3): five facts, never a person."""

    issuer = serializers.CharField(help_text="Who issued it: a name only")
    kind = serializers.CharField(help_text="receipt, admission, studies, card; later more")
    number = serializers.CharField()
    date = serializers.DateField()
    valid = serializers.BooleanField()
    cancelled_on = serializers.DateField(allow_null=True)
