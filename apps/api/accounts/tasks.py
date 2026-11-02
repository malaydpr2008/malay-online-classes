from __future__ import annotations

from celery import shared_task
from django.core.mail import EmailMultiAlternatives


@shared_task(
    name="accounts.send_email",
    autoretry_for=(OSError,),
    retry_backoff=10,
    retry_kwargs={"max_retries": 5},
    ignore_result=True,
)
def send_email(
    *, subject: str, body: str, to: list[str], from_email: str, html: str | None = None
) -> None:
    """Deliver a pre-rendered message (rendering happens in the request, in the user's language)."""
    message = EmailMultiAlternatives(subject, body, from_email, to)
    if html:
        message.attach_alternative(html, "text/html")
    message.send()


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
