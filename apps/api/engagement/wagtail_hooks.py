"""The moderation queue in /cms-admin/ (FR-017 to FR-019, research R8). The admin's staff 2FA
policy applies; `engagement.moderate_comment` decides who gets in. Nothing is edited here."""

from __future__ import annotations

from typing import Any

import django_filters  # type: ignore[import-untyped]
from django.conf import settings
from django.db.models import QuerySet
from django.urls import reverse
from django.utils.html import format_html
from django.utils.text import Truncator
from wagtail import hooks
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.menu import MenuItem
from wagtail.admin.ui.tables import Column, DateColumn
from wagtail.permission_policies.base import BasePermissionPolicy
from wagtail.snippets.bulk_actions.snippet_bulk_action import SnippetBulkAction
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from accounts.models import User
from courses.models import CoursePage
from courses.paths import course_path, lesson_path
from qa.models import QuestionPage
from qa.public import question_path
from workspace import attention

from . import selectors, services, targets
from .models import Comment, CommentForReview

PERMISSION = "engagement.moderate_comment"
Q_HIDDEN = "hidden"
REPORTED = "reported"


class ModerationPolicy(BasePermissionPolicy):
    """One permission: moderators can see the queue. Decisions go through the bulk actions below."""

    def user_has_permission(self, user: Any, action: str) -> bool:
        return action == "view" and bool(user.is_active and user.has_perm(PERMISSION))

    def user_has_any_permission(self, user: Any, actions: Any) -> bool:
        return any(self.user_has_permission(user, action) for action in actions)

    def users_with_any_permission(self, actions: Any) -> QuerySet[User]:
        if "view" not in actions:
            return User.objects.none()
        return User.objects.filter(is_active=True, groups__permissions__codename="moderate_comment")

    def users_with_permission(self, action: str) -> QuerySet[User]:
        return self.users_with_any_permission([action])

    def user_has_permission_for_instance(self, user: Any, action: str, instance: Any) -> bool:
        return self.user_has_permission(user, action)

    def user_has_any_permission_for_instance(self, user: Any, actions: Any, instance: Any) -> bool:
        return self.user_has_any_permission(user, actions)

    def instances_user_has_any_permission_for(self, user: Any, actions: Any) -> QuerySet[Any]:
        if self.user_has_any_permission(user, actions):
            return self.model.objects.all()
        return self.model.objects.none()

    def instances_user_has_permission_for(self, user: Any, action: str) -> QuerySet[Any]:
        return self.instances_user_has_any_permission_for(user, [action])

    def users_with_any_permission_for_instance(self, actions: Any, instance: Any) -> QuerySet[User]:
        return self.users_with_any_permission(actions)

    def users_with_permission_for_instance(self, action: str, instance: Any) -> QuerySet[User]:
        return self.users_with_any_permission([action])


class QueueFilterSet(WagtailFilterSet):
    reason = django_filters.ChoiceFilter(
        label="Show",
        method="filter_reason",
        empty_label="Everything to review",
        choices=[
            (REPORTED, "Reported"),
            (Comment.HeldReason.PROFANITY.value, "Listed word"),
            (Comment.HeldReason.NEW_ACCOUNT.value, "New account"),
            (Q_HIDDEN, "Hidden (can be restored)"),
        ],
    )

    class Meta:
        model = CommentForReview
        fields: list[str] = []

    def filter_reason(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return selectors.queue_reason(queryset, value)

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        chosen = self.form.cleaned_data.get("reason")
        if not chosen:
            queryset = selectors.open_items(queryset)
        return super().filter_queryset(queryset)


def _content(comment: CommentForReview) -> str:
    page = targets.page_of(comment)
    if page is None:
        return "—"
    specific = page.specific
    if isinstance(specific, QuestionPage):
        path, kind = question_path(specific), "Question: "
    elif isinstance(specific, CoursePage):
        path, kind = course_path(specific), ""
    else:
        path, kind = lesson_path(specific), ""
    return format_html(
        '{}<a href="{}" target="_blank" rel="noopener">{}</a>',
        kind,
        f"{settings.SITE_URL}{path}",
        specific.title,
    )


def _author(comment: CommentForReview) -> str:
    author = comment.author
    if author is None:
        return "—"
    return f"{author.full_name} <{author.email}>" if author.full_name else str(author.email)


def _why(comment: CommentForReview) -> str:
    parts = []
    if comment.state == Comment.State.HIDDEN:
        parts.append("Hidden")
    if comment.state == Comment.State.HELD:
        parts.append(comment.get_held_reason_display())
    if comment.flagged_words:
        parts.append(", ".join(comment.flagged_words))
    reports = [row for row in comment.reports.all() if row.closed_at is None]
    if reports:
        reasons = ", ".join(sorted({row.get_reason_display() for row in reports}))
        notes = "; ".join(row.note for row in reports if row.note)
        parts.append(f"{len(reports)} report(s): {reasons}" + (f" ({notes})" if notes else ""))
    return " · ".join(parts)


class CommentsToReviewViewSet(SnippetViewSet):
    model = CommentForReview
    icon = "comment"
    menu_label = "Comments to review"
    menu_order = 270
    add_to_admin_menu = True
    filterset_class = QueueFilterSet
    search_fields = ["text"]  # slice 018c: every list searches
    search_backend_name = None  # a plain database filter: the model is not in the search index
    copy_view_enabled = False
    inspect_view_enabled = False
    list_per_page = 50
    ordering = ["created_at"]

    list_display = [
        Column("text", label="Comment", accessor=lambda c: Truncator(c.text).chars(400)),
        Column("author", label="Author", accessor=_author),
        Column("why", label="Why it's here", accessor=_why),
        Column("content", label="On", accessor=_content),
        DateColumn("created_at", label="Posted"),
    ]

    @property
    def permission_policy(self) -> ModerationPolicy:
        return ModerationPolicy(self.model)

    def get_queryset(self, request: Any) -> QuerySet[Any]:
        return (
            selectors.reviewable(CommentForReview.objects.all())
            .select_related("author")
            .prefetch_related("reports")
            .order_by("created_at")
        )

    @property
    def menu_item_class(self) -> type[MenuItem]:
        policy = self.permission_policy

        class QueueMenuItem(MenuItem):
            def is_shown(self, request: Any) -> bool:
                return policy.user_has_permission(request.user, "view")

            def render_component(self, request: Any) -> Any:
                component = super().render_component(request)
                count = attention.count(request, "comments")
                if count:
                    component.label = f"{component.label} ({count})"
                return component

        return QueueMenuItem


class ModerationBulkAction(SnippetBulkAction):
    template_name = "engagement/bulk_confirm.html"
    models = [CommentForReview]

    @property
    def queue_url(self) -> str:
        viewset: Any = getattr(CommentForReview, "snippet_viewset")  # noqa: B009
        return reverse(viewset.get_url_name("list"))

    def check_perm(self, obj: Any) -> bool:
        return bool(self.request.user.has_perm(PERMISSION))

    def object_context(self, snippet: Any) -> dict[str, Any]:
        return {"item": snippet, "edit_url": self.queue_url}

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return {**super().get_context_data(**kwargs), "verb": self.display_name}


class ApproveBulkAction(ModerationBulkAction):
    display_name = "Approve"
    action_type = "approve"
    aria_label = "Approve selected comments"
    action_priority = 10
    classes = {"button-secondary"}

    @classmethod
    def execute_action(cls, objects: Any, user: Any = None, **kwargs: Any) -> tuple[int, int]:
        done = sum(services.approve(item.pk, kwargs["self"].request.user) for item in objects)
        return done, len(objects) - done

    def get_success_message(self, num_parent_objects: int, num_child_objects: int) -> str:
        extra = f" {num_child_objects} already handled." if num_child_objects else ""
        return f"Approved {num_parent_objects}.{extra}"


class HideBulkAction(ModerationBulkAction):
    display_name = "Hide"
    action_type = "hide"
    aria_label = "Hide selected comments"
    action_priority = 20
    classes = {"serious"}

    @classmethod
    def execute_action(cls, objects: Any, user: Any = None, **kwargs: Any) -> tuple[int, int]:
        done = sum(services.hide(item.pk, kwargs["self"].request.user) for item in objects)
        return done, len(objects) - done

    def get_success_message(self, num_parent_objects: int, num_child_objects: int) -> str:
        extra = f" {num_child_objects} already handled." if num_child_objects else ""
        return f"Hidden {num_parent_objects}.{extra}"


register_snippet(CommentsToReviewViewSet)
hooks.register("register_bulk_action", ApproveBulkAction)
hooks.register("register_bulk_action", HideBulkAction)


def _queue_url() -> str:
    viewset: Any = getattr(CommentForReview, "snippet_viewset")  # noqa: B009
    return reverse(viewset.get_url_name("list"))


attention.register(
    key="comments",
    label="Comments to review",
    icon="comment",
    order=10,
    count=lambda user: selectors.queue_count(),
    allowed=lambda user: bool(user.is_active and user.has_perm(PERMISSION)),
    url=_queue_url,
)
