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
