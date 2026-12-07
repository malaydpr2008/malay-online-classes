"""The workspace's shape: branding, dashboard panels, grouped menu, report pages (slice 015)."""

from __future__ import annotations

from typing import Any

from django.templatetags.static import static
from django.urls import include, path, reverse
from django.utils.html import format_html
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from . import attention, hindi, menu
from .models import UPDATE_HINDI, VIEW_AUDIT, VIEW_COURSE_ANALYTICS, VIEW_LEARNERS
from .panels import AttentionPanel, ChecklistPanel, KpiPanel, QuickActionsPanel

# Wagtail's own panels that stay on the dashboard (FR-007): content waiting for this person's
# review, their own submissions, their recent edits and the pages they locked
KEEP = {
    "workflow_objects_to_moderate",
    "user_objects_in_workflow_moderation",
    "recent_edits",
    "locked_pages",
}


@hooks.register("insert_global_admin_css")
def workspace_css() -> str:
    return format_html('<link rel="stylesheet" href="{}">', static("workspace/workspace.css"))


@hooks.register("construct_homepage_panels")
def dashboard_panels(request: Any, panels: list[Any]) -> None:
    kept = [panel for panel in panels if getattr(panel, "name", "") in KEEP]
    panels[:] = [QuickActionsPanel(), ChecklistPanel(), AttentionPanel(), KpiPanel(), *kept]


@hooks.register("register_admin_urls")
def workspace_urls() -> list[Any]:
    from . import views

    patterns = [
        path("courses/", views.CourseAnalyticsView.as_view(), name="course_analytics"),
        path("courses/<int:course_id>/", views.CourseFunnelView.as_view(), name="course_funnel"),
        path("learners/", views.LearnersView.as_view(), name="learners"),
        path("learners/<int:user_id>/", views.LearnerView.as_view(), name="learner"),
        path("audit/", views.AuditView.as_view(), name="audit"),
        path("hindi/", views.HindiToUpdateView.as_view(), name="hindi"),
        path(
            "hindi/<str:kind>/<int:pk>/up-to-date/",
            views.mark_up_to_date,
            name="hindi_mark",
        ),
    ]
    return [path("reports/", include((patterns, "workspace"), namespace="workspace"))]


class PermissionMenuItem(MenuItem):
    """Shown to active staff who hold one permission."""

    def __init__(self, label: str, url: str, permission: str, **kwargs: Any) -> None:
        self.permission = permission
        super().__init__(label, url, **kwargs)

    def is_shown(self, request: Any) -> bool:
        return bool(request.user.is_active and request.user.has_perm(self.permission))


@hooks.register("register_admin_menu_item")
def dashboard_menu_item() -> MenuItem:
    return menu.dashboard_item()


@hooks.register("register_reports_menu_item")
def course_analytics_menu_item() -> MenuItem:
    return PermissionMenuItem(
        "Course analytics",
        reverse("workspace:course_analytics"),
        VIEW_COURSE_ANALYTICS,
        name="course-analytics",
        icon_name="doc-full-inverse",
        order=100,
    )


@hooks.register("register_reports_menu_item")
def learners_menu_item() -> MenuItem:
    return PermissionMenuItem(
        "Learners",
        reverse("workspace:learners"),
        VIEW_LEARNERS,
        name="learners",
        icon_name="group",
        order=950,
    )


@hooks.register("register_reports_menu_item")
def audit_menu_item() -> MenuItem:
    return PermissionMenuItem(
        "Audit",
        reverse("workspace:audit"),
        VIEW_AUDIT,
        name="audit",
        icon_name="history",
        order=960,
    )


@hooks.register("register_reports_menu_item")
def hindi_menu_item() -> MenuItem:
    return PermissionMenuItem(
        "Hindi to update",
        reverse("workspace:hindi"),
        UPDATE_HINDI,
        name="hindi-to-update",
        icon_name="globe",
        order=940,
    )


@hooks.register("register_settings_menu_item")
def users_and_roles_menu_item() -> MenuItem:
    # users and roles are edited only in the system admin (slice 001 role rules)
    return PermissionMenuItem(
        "Users and roles",
        reverse("admin:accounts_user_changelist"),
        VIEW_LEARNERS,
        name="users-and-roles",
        icon_name="user",
        order=600,
    )


@hooks.register("construct_main_menu", order=1000)  # after every other app's own changes
def group_menu(request: Any, menu_items: list[Any]) -> None:
    menu.arrange(request, menu_items)


# ── Hindi to update (slice 018c US3) ─────────────────────────────────────────────────────────


@hooks.register("register_log_actions")
def hindi_log_actions(actions: Any) -> None:
    actions.register_action(hindi.MARK_ACTION, hindi.MARK_LABEL, hindi.MARK_LABEL)


def may_update_hindi(user: Any) -> bool:
    return bool(user.is_active and user.has_perm(UPDATE_HINDI))


attention.register(
    key="hindi",
    label="Hindi to update",
    icon="globe",
    order=60,  # after the queues of people and the system problems
    count=hindi.count,
    allowed=may_update_hindi,
    url=lambda: reverse("workspace:hindi"),
)
