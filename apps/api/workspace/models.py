"""The workspace stores no rows of its own: every number is derived (015 data-model.md).

Slice 018c's "Up to date" marks are Wagtail log entries on the Hindi item, not rows here."""

from __future__ import annotations

from django.db import models

VIEW_KPIS = "workspace.view_kpis"
VIEW_COURSE_ANALYTICS = "workspace.view_course_analytics"
VIEW_LEARNERS = "workspace.view_learners"
VIEW_AUDIT = "workspace.view_audit"
UPDATE_HINDI = "workspace.update_hindi"  # slice 018c


class Access(models.Model):
    """Permission holder only (never instantiated): who may open the numbers and the reports."""

    class Meta:
        default_permissions = ()
        permissions = [
            ("view_kpis", "Can see the dashboard's KPIs and the getting-started checklist"),
            ("view_course_analytics", "Can see course analytics"),
            ("view_learners", "Can look up learners"),
            ("view_audit", "Can read the audit trail in the workspace"),
            ("update_hindi", "Can see and mark Hindi to update"),
        ]

    def __str__(self) -> str:
        return "Workspace access"
