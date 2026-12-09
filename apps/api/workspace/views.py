"""The workspace's report pages (US4, US5). Read-only: every view answers GET only, except the
"Up to date" mark of Hindi to update (slice 018c), a POST that only writes a log entry."""

from __future__ import annotations

import contextlib
import csv
from datetime import datetime, time, timedelta
from typing import Any

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import (
    Http404,
    HttpRequest,
    HttpResponse,
    HttpResponseBase,
    StreamingHttpResponse,
)
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView
from wagtail.admin.views.generic.base import WagtailAdminTemplateMixin

from accounts import audit as account_audit
from accounts.models import AuthEvent

from . import audit, hindi, learner_profiles, learners, metrics, periods
from .models import UPDATE_HINDI, VIEW_AUDIT, VIEW_COURSE_ANALYTICS, VIEW_LEARNERS
from .scope import courses_for, scope_key, sees_all_courses

SORTS = {
    "started": lambda row: (-row.started, row.title.lower()),
    "completed": lambda row: (-row.completed, row.title.lower()),
    "rate": lambda row: (row.rate is None, -(row.rate or 0), row.title.lower()),
    "title": lambda row: row.title.lower(),
}
CSV_HEADER = [
    "Course",
    "Lessons",
    "Learners started",
    "Learners completed",
    "Completion rate (%)",
    "Drop-off lesson",
]


class WorkspacePage(WagtailAdminTemplateMixin, TemplateView):
    """A read-only admin page behind one permission."""

    permission = ""
    http_method_names = ["get", "head", "options"]

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        if not (request.user.is_active and request.user.has_perm(self.permission)):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_page_title(self) -> str:
        return str(self.page_title)

    def crumbs(self) -> list[tuple[str, str]]:
        """(label, url) after Home; the last one is this page."""
        return [(self.get_page_title(), "")]

    def get_breadcrumbs_items(self) -> list[dict[str, str]]:
        return [
            *self.breadcrumbs_items,
            *({"url": url, "label": label} for label, url in self.crumbs()),
        ]

    def chosen_period(self) -> periods.Period:
        key = periods.clean_key(self.request.GET.get("period"), allow_all=True)
        return periods.from_key(key or str(periods.DEFAULT))


def _period_choices(current: str, base: str, extra: str = "") -> list[dict[str, Any]]:
    labels = [(str(days), f"{days} days") for days in periods.DAYS] + [(periods.ALL, "All time")]
    return [
        {
            "key": key,
            "label": label,
            "url": f"{base}?period={key}{extra}",
            "current": key == current,
        }
        for key, label in labels
    ]


class CourseAnalyticsView(WorkspacePage):
    template_name = "workspace/course_analytics.html"
    permission = VIEW_COURSE_ANALYTICS
    header_icon = "doc-full-inverse"
    page_title = "Course analytics"

    def report(self) -> tuple[periods.Period, str, list[metrics.CourseRow]]:
        user = self.request.user
        period = self.chosen_period()
        rows = metrics.cached_course_report(period, list(courses_for(user)), scope_key(user))
        sort = self.request.GET.get("sort", "")
        if sort in SORTS:
            rows = sorted(rows, key=SORTS[sort])
        else:
            sort = ""
        return period, sort, rows

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        if request.GET.get("export") != "csv":
            return super().get(request, *args, **kwargs)
        period, _, rows = self.report()
        account_audit.record(
            AuthEvent.Event.REPORT_EXPORTED,
            detail={"report": "course analytics", "period": period.key},
            request=request,
        )
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        name = f"course-analytics-{period.key}.csv"
        response["Content-Disposition"] = f'attachment; filename="{name}"'
        writer = csv.writer(response, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        for row in rows:
            rate = "" if row.rate is None else row.rate
            writer.writerow(
                [row.title, row.lessons, row.started, row.completed, rate, row.drop_off]
            )
        return response

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        period, sort, rows = self.report()
        base = reverse("workspace:course_analytics")
        sorting = f"&sort={sort}" if sort else ""
        context.update(
            rows=rows,
            period=period,
            sort=sort,
            periods=_period_choices(period.key, base, sorting),
            sort_base=f"{base}?period={period.key}&sort=",
            csv_url=f"{base}?period={period.key}&export=csv{sorting}",
            minimum=metrics.MIN_LEARNERS,
            own_only=not sees_all_courses(self.request.user),
        )
        return context


class CourseFunnelView(WorkspacePage):
    template_name = "workspace/course_funnel.html"
    permission = VIEW_COURSE_ANALYTICS
    header_icon = "doc-full-inverse"
    page_title = "Course analytics"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        user = self.request.user
        period = self.chosen_period()
        rows = metrics.cached_course_report(period, list(courses_for(user)), scope_key(user))
        row = next((row for row in rows if row.course_id == self.kwargs["course_id"]), None)
        if row is None:  # not public, or not one of this Instructor's courses
            raise Http404
        widest = max((lesson.started for lesson in row.funnel), default=0) or 1
        base = reverse("workspace:course_funnel", args=[row.course_id])
        context.update(
            row=row,
            period=period,
            periods=_period_choices(period.key, base),
            lessons=[
                {
                    "lesson": lesson,
                    "started_width": lesson.started * 100 // widest,
                    "completed_width": lesson.completed * 100 // widest,
                }
                for lesson in row.funnel
            ],
            back=f"{reverse('workspace:course_analytics')}?period={period.key}",
            minimum=metrics.MIN_LEARNERS,
        )
        return context

    def crumbs(self) -> list[tuple[str, str]]:
        return [("Course analytics", reverse("workspace:course_analytics")), ("Course", "")]


class LearnersView(WorkspacePage):
    template_name = "workspace/learners.html"
    permission = VIEW_LEARNERS
    header_icon = "group"
    page_title = "Learners"

    def found(self) -> tuple[str, str, learner_profiles.Filters, Any]:
        query = self.request.GET.get("q", "")[:100]
        role = self.request.GET.get("role", "")
        filters = learner_profiles.parse(self.request.GET)
        users = learners.search(
            query,
            role,
            filters.phone,
            filters.answers,
            filters.texts,
            verified=filters.verified,
            telegram=filters.telegram,
        )
        return query, role, filters, users

    def get(  # type: ignore[override]  # the CSV streams (StreamingHttpResponse)
        self, request: HttpRequest, *args: Any, **kwargs: Any
    ) -> HttpResponseBase:
        if request.GET.get("export") != "csv":
            return super().get(request, *args, **kwargs)
        _, _, _, users = self.found()
        params = request.GET.copy()
        params.pop("export", None)
        params.pop("p", None)
        account_audit.record(
            AuthEvent.Event.REPORT_EXPORTED,
            detail={"report": "learners", "filters": params.urlencode()},
            request=request,
        )
        writer = csv.writer(_Echo(), lineterminator="\n")
        response = StreamingHttpResponse(
            (writer.writerow(row) for row in learner_profiles.csv_rows(users)),
            content_type="text/csv; charset=utf-8",
        )
        response["Content-Disposition"] = 'attachment; filename="learners.csv"'
        return response

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        query, role, filters, users = self.found()
        paginator = Paginator(users, learners.PAGE)
        page = paginator.get_page(self.request.GET.get("p"))
        users = list(page.object_list)
        methods = learners.methods_of(users)
        params = self.request.GET.copy()
        params.pop("p", None)
        context.update(
            query=query,
            role=role,
            page=page,
            rows=[{"user": user, "methods": methods[user.pk]} for user in users],
            total=paginator.count,
            base_query=params.urlencode(),
            phone=filters.phone,
            phone_options=learner_profiles.PHONE,
            verified=filters.verified,
            verified_options=learner_profiles.VERIFIED,
            telegram=filters.telegram,
            telegram_options=learner_profiles.TELEGRAM,
            profile_controls=learner_profiles.controls(filters),
            filtered=filters.active,
            csv_url=f"?{params.urlencode()}&export=csv" if params else "?export=csv",
        )
        return context


class _Echo:
    """A file-like object for csv.writer that hands each row back (streamed CSV)."""

    def write(self, value: str) -> str:
        return value


class LearnerView(WorkspacePage):
    template_name = "workspace/learner.html"
    permission = VIEW_LEARNERS
    header_icon = "user"
    page_title = "Learner"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        found = learners.facts(self.kwargs["user_id"])
        if found is None:
            raise Http404
        account_audit.record(
            AuthEvent.Event.LEARNER_VIEWED, target=found.user, request=self.request
        )
        context.update(
            facts=found,
            profile=learner_profiles.profile_of(found.user),
            telegram=learner_profiles.TELEGRAM[learner_profiles.telegram_state(found.user)],
            edit_url=reverse("admin:accounts_user_change", args=[found.user.pk]),
            back=reverse("workspace:learners"),
        )
        return context

    def crumbs(self) -> list[tuple[str, str]]:
        return [("Learners", reverse("workspace:learners")), ("Account", "")]


class AuditFilter(forms.Form):
    kind = forms.ChoiceField(required=False, choices=[("", "Everything"), *audit.KINDS])
    start = forms.DateField(
        required=False, label="From", widget=forms.DateInput(attrs={"type": "date"})
    )
    end = forms.DateField(
        required=False, label="To", widget=forms.DateInput(attrs={"type": "date"})
    )
    staff = forms.EmailField(required=False, label="Staff member (email)")


def _day(day: Any, plus: int = 0) -> datetime | None:
    if not day:
        return None
    return datetime.combine(day + timedelta(days=plus), time.min, tzinfo=periods.KOLKATA)


class AuditView(WorkspacePage):
    template_name = "workspace/audit.html"
    permission = VIEW_AUDIT
    header_icon = "history"
    page_title = "Audit"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        form = AuditFilter(self.request.GET or None)
        values = form.cleaned_data if form.is_valid() else {}
        actor_id, unknown = None, False
        if values.get("staff"):
            actor = get_user_model().objects.filter(email__iexact=values["staff"]).first()
            actor_id, unknown = (actor.pk, False) if actor else (None, True)
        before = None
        with contextlib.suppress(ValueError):
            before = datetime.fromisoformat(self.request.GET.get("before", ""))
        rows: list[audit.Row] = []
        older = None
        if not unknown:
            rows, older = audit.rows(
                kind=values.get("kind", ""),
                actor_id=actor_id,
                start=_day(values.get("start")),
                end=_day(values.get("end"), plus=1),
                before=before,
            )
        params = self.request.GET.copy()
        params.pop("before", None)
        if older:
            params["before"] = older.isoformat()
        context.update(form=form, rows=rows, older=params.urlencode() if older else "")
        return context


class HindiToUpdateView(WorkspacePage):
    """Hindi pages and Saved blocks whose English a person published later (slice 018c US3)."""

    template_name = "workspace/hindi.html"
    permission = UPDATE_HINDI
    header_icon = "globe"
    page_title = "Hindi to update"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        paginator = Paginator(hindi.waiting(self.request.user), PAGE_SIZE)
        page = paginator.get_page(self.request.GET.get("p"))
        context.update(page=page, rows=page.object_list, total=paginator.count)
        return context


PAGE_SIZE = 50


@require_POST
def mark_up_to_date(request: HttpRequest, kind: str, pk: int) -> HttpResponse:
    """Takes one item off the list until a person publishes the English again (FR-017)."""
    if not (request.user.is_active and request.user.has_perm(UPDATE_HINDI)):
        raise PermissionDenied
    hindi.mark(request.user, kind, pk)
    messages.success(request, "Marked up to date")
    url = reverse("workspace:hindi")
    page = request.POST.get("p", "")
    return redirect(f"{url}?p={page}" if page.isdigit() else url)
