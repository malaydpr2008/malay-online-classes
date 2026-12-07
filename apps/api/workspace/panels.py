"""The dashboard's panels (US1, US3). Each renders nothing for staff who may not see it."""

from __future__ import annotations

from typing import Any

from django.urls import reverse
from wagtail.admin.ui.components import Component

from . import attention, checklist, metrics, periods, preferences, quick_actions
from .models import VIEW_KPIS
from .scope import courses_for


class QuickActionsPanel(Component):
    """The first row: the forms this person may open in one click (slice 018c US4)."""

    name = "workspace_quick_actions"
    template_name = "workspace/panels/quick_actions.html"
    order = 0

    def get_context_data(self, parent_context: Any) -> dict[str, Any]:
        return {"actions": quick_actions.shown(parent_context["request"])}


class AttentionPanel(Component):
    name = "workspace_attention"
    template_name = "workspace/panels/attention.html"
    order = 10

    def get_context_data(self, parent_context: Any) -> dict[str, Any]:
        request = parent_context["request"]
        return {
            "items": attention.items(request),
            "can_act": attention.can_act(request),
        }


class KpiPanel(Component):
    name = "workspace_kpis"
    template_name = "workspace/panels/kpis.html"
    order = 20

    def get_context_data(self, parent_context: Any) -> dict[str, Any]:
        request = parent_context["request"]
        user = request.user
        if not user.has_perm(VIEW_KPIS):
            return {"allowed": False}
        chosen = periods.clean_key(request.GET.get("period"))
        if chosen:
            preferences.remember_period(user, chosen)
        key = chosen or preferences.period_key(user)
        period = periods.from_key(key)
        found = metrics.cached_kpis(period, list(courses_for(user)))
        home = reverse("wagtailadmin_home")
        return {
            "allowed": True,
            "period": period,
            "choices": [
                {
                    "key": str(days),
                    "label": f"{days} days",
                    "url": f"{home}?period={days}",
                    "current": str(days) == key,
                }
                for days in periods.DAYS
            ],
            "cards": [
                ("New learners", found.new_learners, "Accounts created"),
                ("Active learners", found.active_learners, "Signed-in learners who studied"),
                ("Lesson completions", found.completions, "Lessons marked complete"),
            ],
            "top_courses": found.top_courses,
            "as_of": found.as_of,
        }


class ChecklistPanel(Component):
    name = "workspace_checklist"
    template_name = "workspace/panels/checklist.html"
    order = 5

    def get_context_data(self, parent_context: Any) -> dict[str, Any]:
        request = parent_context["request"]
        return checklist.for_dashboard(request)
