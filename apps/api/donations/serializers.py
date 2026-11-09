"""Donation serializers (slice 009, contracts/donations-api.md)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from .models import MAX_PAISE, MESSAGE_MAX, MIN_PAISE, NAME_MAX, UTM_MAX


class DonationIntentCreateSerializer(serializers.Serializer):
    """Everything is optional (FR-015). `website` is a bot trap the web keeps empty."""

    amount = serializers.DecimalField(
        max_digits=9,
        decimal_places=2,
        required=False,
        allow_null=True,
        help_text="Rupees, more than 0, at most 10,00,000, up to 2 decimals",
        error_messages={
            "invalid": _("Enter an amount in rupees, like 500."),
            "max_decimal_places": _("Use at most 2 decimals."),
            "max_digits": _("The amount can be at most ₹10,00,000."),
            "max_whole_digits": _("The amount can be at most ₹10,00,000."),
        },
    )
    name = serializers.CharField(max_length=NAME_MAX, required=False, allow_blank=True, default="")
    message = serializers.CharField(
        max_length=MESSAGE_MAX, required=False, allow_blank=True, default=""
    )
    show_on_wall = serializers.BooleanField(required=False, default=False)
    utm_source = serializers.CharField(
        max_length=UTM_MAX, required=False, allow_blank=True, default=""
    )
    utm_medium = serializers.CharField(
        max_length=UTM_MAX, required=False, allow_blank=True, default=""
    )
    utm_campaign = serializers.CharField(
        max_length=UTM_MAX, required=False, allow_blank=True, default=""
    )
    website = serializers.CharField(
        required=False, allow_blank=True, default="", help_text="Leave empty"
    )

    def validate_amount(self, value: Decimal | None) -> int | None:
        if value is None:
            return None
        paise = int(value * 100)
        if paise < MIN_PAISE:
            raise serializers.ValidationError(_("The amount must be at least ₹1."))
        if paise > MAX_PAISE:
            raise serializers.ValidationError(_("The amount can be at most ₹10,00,000."))
        return paise

    def to_internal_value(self, data: Any) -> Any:
        values = super().to_internal_value(data)
        values["amount_paise"] = values.pop("amount", None)
        return values


class DonationIntentCreatedSerializer(serializers.Serializer):
    ok = serializers.BooleanField()


class DonationIntentErrorSerializer(serializers.Serializer):
    code = serializers.ChoiceField(choices=["invalid", "rejected"])
    fields = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField()), required=False
    )


class UpiAppSerializer(serializers.Serializer):
    id = serializers.ChoiceField(choices=["gpay", "phonepe", "paytm", "other"])
    link = serializers.CharField()


class UpiPayloadSerializer(serializers.Serializer):
    """How to pay by UPI, built by `donations.upi` (the web never builds a UPI link)."""

    vpa = serializers.CharField()
    payee_name = serializers.CharField()
    link = serializers.CharField(help_text="upi://pay?… without an amount")
    qr_text = serializers.CharField(help_text="What the QR encodes; never carries an amount")
    prefill_amounts = serializers.BooleanField()
    apps = UpiAppSerializer(many=True, help_text="iOS: one link per app, then `other`")
