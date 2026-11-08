"""The learner's email when their suggestion is answered (FR-017, research R9)."""

from __future__ import annotations

from celery import shared_task
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone, translation

from accounts.tasks import send_email
from courses.public import localized_page

from .models import QuestionSuggestion
from .public import is_public, question_path

DEFAULT_LANGUAGE = "en"


@shared_task(name="qa.notify_answered", ignore_result=True)
def notify_answered(suggestion_id: int) -> int:
    """One email per suggestion, ever: `notified_at` is claimed before anything is sent."""
    suggestion = (
        QuestionSuggestion.objects.select_related("user", "question")
        .filter(pk=suggestion_id, status=QuestionSuggestion.Status.ANSWERED)
        .first()
    )
    if suggestion is None or suggestion.question is None or not suggestion.user.is_active:
        return 0
    if not is_public(suggestion.question):
        return 0
    claimed = QuestionSuggestion.objects.filter(pk=suggestion_id, notified_at__isnull=True).update(
        notified_at=timezone.now()
    )
    if not claimed:
        return 0
    user = suggestion.user
    language = user.preferred_language or DEFAULT_LANGUAGE
    with translation.override(language):
        page, _ = localized_page(suggestion.question, language)
        prefix = "" if language == DEFAULT_LANGUAGE else f"/{language}"
        context = {
            "title": page.title,
            "asked": suggestion.title,
            "url": f"{settings.SITE_URL}{prefix}{question_path(suggestion.question)}",
        }
        subject = render_to_string("qa/email/answered_subject.txt", context)
        body = render_to_string("qa/email/answered_message.txt", context)
    send_email.delay(
        subject=" ".join(subject.split()),
        body=body,
        to=[user.email],
        from_email=settings.DEFAULT_FROM_EMAIL,
    )
    return 1
