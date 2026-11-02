import hmac
import logging

from django.conf import settings
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from . import health

logger = logging.getLogger(__name__)


class HealthReadinessView(APIView):
    """Readiness: database, cache and worker. 200 only when everything is ok, otherwise 503."""

    permission_classes = [AllowAny]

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

    def get(self, request: Request) -> Response:
        return Response({"status": "ok"})


class UploadHookView(APIView):
    """tusd hook receiver (stub until slice 004). Internal only and secret-protected."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    def post(self, request: Request) -> Response:
        expected = settings.TUSD_HOOK_SECRET
        supplied = request.headers.get("X-Hook-Secret") or request.query_params.get("token", "")
        if not expected or not hmac.compare_digest(supplied.encode(), expected.encode()):
            return Response({"detail": "forbidden"}, status=403)
        data = request.data if isinstance(request.data, dict) else {}
        upload = (data.get("Event") or {}).get("Upload") or {}
        logger.info("tusd hook received: type=%s upload=%s", data.get("Type"), upload.get("ID"))
        return Response({})
