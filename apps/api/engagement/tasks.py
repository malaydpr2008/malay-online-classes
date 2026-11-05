"""The instructor's email about a new comment (FR-025, research R14)."""

from __future__ import annotations

from celery import shared_task
from django.conf import settings
from django.db.models import Q
from django.template.loader import render_to_string
from django.utils import timezone, translation
from django.utils.text import Truncator

from accounts.tasks import send_email
from courses.models import CourseInstructor
from courses.public import localized_page

from . import targets
from .models import Comment
from .names import short_name

EXCERPT = 300
DEFAULT_LANGUAGE = "en"


@shared_task(name="engagement.notify_instructors", ignore_result=True)
def notify_instructors(comment_id: int) -> int:
    """One email per comment, ever: `notified_at` is claimed before anything is sent."""
    comment = (
        Comment.objects.select_related("author")
        .filter(pk=comment_id, state=Comment.State.VISIBLE)
        .first()
    )
    target = targets.of_comment(comment) if comment is not None else None
    if comment is None or target is None or target.course is None:
        return 0
    claimed = Comment.objects.filter(pk=comment_id, notified_at__isnull=True).update(
        notified_at=timezone.now()
    )
    if not claimed:
        return 0

    links = CourseInstructor.objects.filter(
        ~Q(instructor__user=comment.author_id),
        page=target.course,
        instructor__user__is_active=True,
    ).select_related("instructor__user")
    recipients = {link.instructor.user_id: link.instructor.user for link in links}.values()
    author = short_name(comment.author.full_name) if comment.author else None
    for user in recipients:
        language = user.preferred_language or DEFAULT_LANGUAGE
        with translation.override(language):
            page, _ = localized_page(target.page, language)
            prefix = "" if language == DEFAULT_LANGUAGE else f"/{language}"
            context = {
                "title": page.title,
                "author": author,
                "excerpt": Truncator(comment.text).chars(EXCERPT),
                "url": f"{settings.SITE_URL}{prefix}{target.path}#comment-{comment.pk}",
            }
            subject = render_to_string("engagement/email/new_comment_subject.txt", context)
            body = render_to_string("engagement/email/new_comment_message.txt", context)
        send_email.delay(
            subject=" ".join(subject.split()),
            body=body,
            to=[user.email],
            from_email=settings.DEFAULT_FROM_EMAIL,
        )
    return len(recipients)
