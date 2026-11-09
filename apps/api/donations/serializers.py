"""Donation serializers (slice 009, contracts/donations-api.md)."""

from __future__ import annotations

from rest_framework import serializers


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
