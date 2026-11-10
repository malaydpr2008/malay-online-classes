from __future__ import annotations

import logging
from typing import Any

from celery import shared_task
from django.core.mail import EmailMultiAlternatives

logger = logging.getLogger(__name__)

# 10, 20, 40, 80, 160 s: covers a provider hiccup; a daily limit is logged, not retried all day
MAX_EMAIL_RETRIES = 5


def mask_address(address: str) -> str:
    """a***@example.com: enough to find the job, not the person (slice 014, FR-020)."""
    local, at, domain = address.partition("@")
    return f"{local[:1]}***@{domain}" if at and local and domain else "***"


@shared_task(
    bind=True, name="accounts.send_email", max_retries=MAX_EMAIL_RETRIES, ignore_result=True
)
def send_email(
    self: Any,
    *,
    subject: str,
    body: str,
    to: list[str],
    from_email: str,
    html: str | None = None,
) -> None:
    """Deliver a pre-rendered message (rendering happens in the request, in the user's language).

    SMTP errors can quote the recipient, and Celery logs the error of every retry, so only the
    error's type is passed on; the final failure is logged with masked addresses.
    """
    message = EmailMultiAlternatives(subject, body, from_email, to)
    if html:
        message.attach_alternative(html, "text/html")
    try:
        message.send()
    except OSError as exc:  # smtplib.SMTPException is an OSError
        if self.request.retries >= MAX_EMAIL_RETRIES:
            logger.error(
                "email %s gave up after %d retries: %r to %s (%s)",
                self.request.id,
                self.request.retries,
                subject,
                ", ".join(mask_address(a) for a in to),
                type(exc).__name__,
            )
            return
        raise self.retry(
            exc=OSError(type(exc).__name__), countdown=10 * 2**self.request.retries
        ) from None


@shared_task(name="accounts.build_export", ignore_result=True)
def build_export(export_id: str) -> None:
    from . import privacy
    from .models import DataExport

    export = DataExport.objects.select_related("user").filter(pk=export_id).first()
    if export is None or export.status != DataExport.Status.PENDING:
        return
    try:
        privacy.build_export(export)
    except Exception:
        DataExport.objects.filter(pk=export_id).update(status=DataExport.Status.FAILED)
        raise


@shared_task(name="accounts.purge_expired_exports", ignore_result=True)
def purge_expired_exports() -> int:
    from . import privacy

    return privacy.purge_expired_exports()


@shared_task(name="accounts.purge_deleted_accounts", ignore_result=True)
def purge_deleted_accounts() -> int:
    from . import privacy

    return privacy.purge_deleted_accounts()


@shared_task(name="accounts.purge_unverified_accounts", ignore_result=True)
def purge_unverified_accounts() -> int:
    from . import privacy

    return privacy.purge_unverified_accounts()
