import hmac
import logging

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import health, verify
from .serializers import CheckSerializer, LivenessSerializer, ServiceStatusSerializer

logger = logging.getLogger(__name__)


class HealthReadinessView(APIView):
    """Readiness: database, cache and worker. 200 only when everything is ok, otherwise 503."""

    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="health_readiness",
        tags=["health"],
        summary="Readiness — checks database, cache and worker",
        responses={200: ServiceStatusSerializer, 503: ServiceStatusSerializer},
    )
    def get(self, request: Request) -> Response:
        results = health.run_checks()
        overall = health.aggregate(results)
        show_detail = settings.DEBUG or bool(getattr(request.user, "is_staff", False))
        checks = {}
        for name, result in results.items():
            item: dict[str, object] = {"status": result.status, "latency_ms": result.latency_ms}
            if show_detail and result.detail:
                item["detail"] = result.detail
            checks[name] = item
        body = {
            "status": overall,
            "version": settings.APP_VERSION,
            "time": timezone.now().isoformat(),
            "checks": checks,
        }
        return Response(body, status=200 if overall == "ok" else 503)


class HealthLivenessView(APIView):
    """Liveness: the process is up. No dependency checks (used by Docker healthchecks)."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(
        operation_id="health_liveness",
        tags=["health"],
        summary="Liveness — process is up (no dependency checks)",
        responses={200: LivenessSerializer},
    )
    def get(self, request: Request) -> Response:
        return Response({"status": "ok"})


@extend_schema(exclude=True)  # internal: never part of the public contract or client
class UploadHookView(APIView):
    """tusd hook receiver (videos.hooks, slice 004). Internal only and secret-protected."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    def post(self, request: Request) -> Response:
        expected = settings.TUSD_HOOK_SECRET
        supplied = request.headers.get("X-Hook-Secret") or request.query_params.get("token", "")
        if not expected or not hmac.compare_digest(supplied.encode(), expected.encode()):
            return Response({"detail": "forbidden"}, status=403)
        from videos.hooks import handle

        data = request.data if isinstance(request.data, dict) else {}
        upload = (data.get("Event") or {}).get("Upload") or {}
        logger.info("tusd hook received: type=%s upload=%s", data.get("Type"), upload.get("ID"))
        return Response(handle(data))


class CheckView(APIView):
    """`GET /api/v1/check/{code}/`: is a printed paper real? (slice 026, research R3)

    Anybody may ask. Every unknown code gets the same answer, and one address may ask 30 times an
    hour, so codes can't be found by trying.
    """

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "check"

    @extend_schema(
        operation_id="check_retrieve",
        tags=["check"],
        responses={200: CheckSerializer, 404: OpenApiResponse(description="No document")},
    )
    def get(self, request: Request, code: str) -> Response:
        found = verify.check(code)
        response = Response(CheckSerializer(found).data) if found else Response({}, status=404)
        response["Cache-Control"] = "no-store"  # a cancelled paper must say so at once
        response["X-Robots-Tag"] = "noindex"
        return response
