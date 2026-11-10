"""Slice 014 (FR-020): email delivery retries temporary failures and logs permanent ones without
the recipient's full address (the worker log is not a place for personal data)."""

import logging
import smtplib
from unittest import mock

import pytest
from celery.exceptions import Retry

from accounts.tasks import MAX_EMAIL_RETRIES, mask_address, send_email

KWARGS = {
    "subject": "Your sign-up code",
    "body": "123456",
    "to": ["alice.sharma@example.com"],
    "from_email": "no-reply@example.in",
}


def test_mask_address_keeps_only_the_first_letter_and_domain():
    assert mask_address("alice.sharma@example.com") == "a***@example.com"
    assert mask_address("not-an-address") == "***"


def test_a_temporary_failure_is_retried_without_the_address():
    with (
        mock.patch("accounts.tasks.EmailMultiAlternatives.send") as send,
        mock.patch.object(send_email, "retry", side_effect=Retry()) as retry,
    ):
        send.side_effect = smtplib.SMTPServerDisconnected("alice.sharma@example.com went away")
        with pytest.raises(Retry):
            send_email.run(**KWARGS)
    exc = retry.call_args.kwargs["exc"]
    assert "alice" not in str(exc)
    assert retry.call_args.kwargs["countdown"] > 0


def test_a_permanent_failure_is_logged_masked(caplog):
    refused = smtplib.SMTPRecipientsRefused({"alice.sharma@example.com": (550, b"no such user")})
    with (
        mock.patch("accounts.tasks.EmailMultiAlternatives.send", side_effect=refused),
        caplog.at_level(logging.ERROR, logger="accounts.tasks"),
    ):
        result = send_email.apply(kwargs=KWARGS, retries=MAX_EMAIL_RETRIES)
    assert result.successful()  # given up: no endless retry, no raised traceback with the address
    assert "a***@example.com" in caplog.text
    assert "Your sign-up code" in caplog.text
    assert "alice.sharma" not in caplog.text
