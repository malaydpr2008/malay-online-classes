"""POST /api/v1/donations/intents/ (slice 009 US3, contracts/donations-api.md)."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import services
from .serializers import (
    DonationIntentCreatedSerializer,
    DonationIntentCreateSerializer,
    DonationIntentErrorSerializer,
)


class DonationIntentView(APIView):
    """“I donated”: anyone may report; nothing about them is stored (FR-015, FR-016)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "donation"

    @extend_schema(
        operation_id="donation_intents_create",
        tags=["donations"],
        request=DonationIntentCreateSerializer,
        responses={
            201: DonationIntentCreatedSerializer,
            400: DonationIntentErrorSerializer,
            429: None,
        },
    )
    def post(self, request: Request) -> Response:
        data = DonationIntentCreateSerializer(data=request.data)
        if not data.is_valid():
            return Response(
                {"code": "invalid", "fields": data.errors}, status=status.HTTP_400_BAD_REQUEST
            )
        values = data.validated_data
        if values["website"]:
            # the bot trap: tell the bot no, store nothing
            return Response({"code": "rejected"}, status=status.HTTP_400_BAD_REQUEST)
        services.create_intent(
            amount_paise=values["amount_paise"],
            name=values["name"],
            message=values["message"],
            show_on_wall=values["show_on_wall"],
            utm={key: values[key] for key in ("utm_source", "utm_medium", "utm_campaign")},
        )
        return Response({"ok": True}, status=status.HTTP_201_CREATED)
