"""The email about a new comment (FR-025, research R14) to the people behind the content: a
course's instructors, or an article's authors with accounts (slice 018). Never the commenter."""

from __future__ import annotations

from typing import Any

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


def _recipients(target: targets.Target, comment: Comment) -> list[Any]:
    if target.kind == targets.ARTICLE:
        from blog.models import ArticleAuthor

        links = ArticleAuthor.objects.filter(
            ~Q(author__user=comment.author_id),
            page=target.page,
            author__user__is_active=True,
        ).select_related("author__user")
        return list({link.author.user_id: link.author.user for link in links}.values())
    if target.course is None:
        return []
    links = CourseInstructor.objects.filter(
        ~Q(instructor__user=comment.author_id),
        page=target.course,
        instructor__user__is_active=True,
    ).select_related("instructor__user")
    return list({link.instructor.user_id: link.instructor.user for link in links}.values())


def _page_and_url(target: targets.Target, language: str) -> tuple[Any, str]:
    """The version to name in the email (the reader's language when it exists) and its URL."""
    if target.kind == targets.ARTICLE:
        from blog.paths import article_path
        from blog.public import versions

        found = {v.locale.language_code: v for v in versions(target.page.translation_key)}
        page = found.get(language) or target.page
        return page, article_path(page)
    page, _ = localized_page(target.page, language)
    prefix = "" if language == DEFAULT_LANGUAGE else f"/{language}"
    return page, f"{prefix}{target.path}"


@shared_task(name="engagement.notify_instructors", ignore_result=True)  # name kept for queued jobs
def notify_owners(comment_id: int) -> int:
    """One email per comment, ever: `notified_at` is claimed before anything is sent."""
    comment = (
        Comment.objects.select_related("author")
        .filter(pk=comment_id, state=Comment.State.VISIBLE)
        .first()
    )
    target = targets.of_comment(comment) if comment is not None else None
    if comment is None or target is None:
        return 0
    recipients = _recipients(target, comment)
    if not recipients:
        return 0
    claimed = Comment.objects.filter(pk=comment_id, notified_at__isnull=True).update(
        notified_at=timezone.now()
    )
    if not claimed:
        return 0

    author = short_name(comment.author.full_name) if comment.author else None
    for user in recipients:
        language = user.preferred_language or DEFAULT_LANGUAGE
        with translation.override(language):
            page, path = _page_and_url(target, language)
            context = {
                "title": page.title,
                "author": author,
                "excerpt": Truncator(comment.text).chars(EXCERPT),
                "url": f"{settings.SITE_URL}{path}#comment-{comment.pk}",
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


notify_instructors = notify_owners  # the slice 006 name, kept for callers and tests
