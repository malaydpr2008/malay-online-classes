"""The suggestion queue in /cms-admin/ (FR-012, research R7). The admin's staff 2FA policy applies;
`qa.review_suggestion` decides who gets in. Rows open the decision page; nothing is edited here."""

from __future__ import annotations

from typing import Any

import django_filters  # type: ignore[import-untyped]
from django.db.models import QuerySet
from django.utils.text import Truncator
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.menu import MenuItem
from wagtail.admin.ui.tables import Column, DateColumn, TitleColumn
from wagtail.permission_policies.base import BasePermissionPolicy
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from accounts.models import User
from workspace import attention

from . import admin_views
from .models import QuestionSuggestion

PERMISSION = admin_views.PERMISSION
Status = QuestionSuggestion.Status
OPEN = "open"


def open_count() -> int:
    return QuestionSuggestion.objects.filter(status__in=(Status.NEW, Status.ACCEPTED)).count()


class ReviewPolicy(BasePermissionPolicy):
    """One permission: reviewers can see the queue. Decisions go through the decision page."""

    def user_has_permission(self, user: Any, action: str) -> bool:
        return action in ("view", "change") and bool(user.is_active and user.has_perm(PERMISSION))

    def user_has_any_permission(self, user: Any, actions: Any) -> bool:
        return any(self.user_has_permission(user, action) for action in actions)

    def users_with_any_permission(self, actions: Any) -> QuerySet[User]:
        if not {"view", "change"} & set(actions):
            return User.objects.none()
        return User.objects.filter(
            is_active=True, groups__permissions__codename="review_suggestion"
        )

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


class SuggestionFilterSet(WagtailFilterSet):
    status = django_filters.ChoiceFilter(
        label="Show",
        method="filter_status",
        empty_label="Open (new and accepted)",
        choices=Status.choices,
    )

    class Meta:
        model = QuestionSuggestion
        fields: list[str] = []

    def filter_status(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(status=value)

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        if not self.form.cleaned_data.get("status"):
            queryset = queryset.filter(status__in=(Status.NEW, Status.ACCEPTED))
        return super().filter_queryset(queryset)


def _asker(row: QuestionSuggestion) -> str:
    user = row.user
    return f"{user.full_name} <{user.email}>" if user.full_name else str(user.email)


class SuggestionViewSet(SnippetViewSet):
    model = QuestionSuggestion
    icon = "help"
    menu_label = "Suggested questions"
    menu_order = 275
    add_to_admin_menu = True
    filterset_class = SuggestionFilterSet
    search_fields = ["title", "details"]  # slice 018c: every list searches
    search_backend_name = None  # a plain database filter: the model is not in the search index
    copy_view_enabled = False
    inspect_view_enabled = False
    list_per_page = 50
    ordering = ["created_at"]

    list_display = [
        TitleColumn("title", label="Question", get_url=lambda row: _decide_url(row)),
        Column("details", label="Details", accessor=lambda r: Truncator(r.details).chars(200)),
        Column("status", label="Status", accessor="get_status_display"),
        Column("asker", label="Asked by", accessor=_asker),
        Column("words", label="Listed words", accessor=lambda r: ", ".join(r.flagged_words)),
        DateColumn("created_at", label="Sent"),
    ]

    @property
    def permission_policy(self) -> ReviewPolicy:
        return ReviewPolicy(self.model)

    def get_queryset(self, request: Any) -> QuerySet[Any]:
        return QuestionSuggestion.objects.select_related("user").order_by("created_at")

    @property
    def edit_view(self) -> Any:
        return admin_views.SuggestionDecideView.as_view()

    @property
    def menu_item_class(self) -> type[MenuItem]:
        policy = self.permission_policy

        class QueueMenuItem(MenuItem):
            def is_shown(self, request: Any) -> bool:
                return policy.user_has_permission(request.user, "view")

            def render_component(self, request: Any) -> Any:
                component = super().render_component(request)
                count = attention.count(request, "questions")
                if count:
                    component.label = f"{component.label} ({count})"
                return component

        return QueueMenuItem


def _decide_url(row: QuestionSuggestion) -> str:
    from django.urls import reverse

    return reverse("wagtailsnippets_qa_questionsuggestion:edit", args=[row.pk])


register_snippet(SuggestionViewSet)


def _queue_url() -> str:
    from django.urls import reverse

    viewset: Any = getattr(QuestionSuggestion, "snippet_viewset")  # noqa: B009
    return reverse(viewset.get_url_name("list"))


attention.register(
    key="questions",
    label="Suggested questions",
    icon="help",
    order=20,
    count=lambda user: open_count(),
    allowed=lambda user: bool(user.is_active and user.has_perm(PERMISSION)),
    url=_queue_url,
)
