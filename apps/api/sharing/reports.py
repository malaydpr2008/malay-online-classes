"""The Shares report in /cms-admin/ (slice 008 US4, FR-016, research R7).

Counts per content item and channel, filtered by date range and language, with a CSV download.
Only Admin and Super Admin (`sharing.view_shareevent`); the CMS admin's staff 2FA policy applies.
"""

from __future__ import annotations

import csv
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from django import forms
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import HttpRequest, HttpResponse, HttpResponseBase
from django.views.generic import TemplateView
from wagtail.admin.views.generic.base import WagtailAdminTemplateMixin
from wagtail.models import Page

from courses.models import LearningPath

from .models import ShareEvent

PERMISSION = "sharing.view_shareevent"
KOLKATA = ZoneInfo("Asia/Kolkata")
CHANNELS = [str(choice) for choice, _ in ShareEvent.Channel.choices]


class ReportFilter(forms.Form):
    start = forms.DateField(
        required=False, label="From", widget=forms.DateInput(attrs={"type": "date"})
    )
    end = forms.DateField(
        required=False, label="To", widget=forms.DateInput(attrs={"type": "date"})
    )
    language = forms.ChoiceField(
        required=False, choices=[("", "All languages"), *ShareEvent.Language.choices]
    )


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=KOLKATA)


def share_rows(start: date | None, end: date | None, language: str) -> list[dict[str, Any]]:
    """One row per content item: counts per channel and the total, most shared first."""
    events = ShareEvent.objects.all()
    if start:
        events = events.filter(created_at__gte=_day_start(start))
    if end:
        events = events.filter(created_at__lt=_day_start(end + timedelta(days=1)))
    if language:
        events = events.filter(language=language)
    counts = {channel: Count("id", filter=Q(channel=channel)) for channel in CHANNELS}
    grouped = (
        events.values("kind", "key", "campaign")
        .annotate(**counts, total=Count("id"))
        .order_by("-total", "campaign")
    )
    rows: list[dict[str, Any]] = [dict(row) for row in grouped]
    keys = {row["key"] for row in rows}
    # the English title when there is one, else the other language's (slice 018d)
    titles: dict[Any, str] = {}
    for model in (Page, LearningPath):
        found = model.objects.filter(translation_key__in=keys).values_list(
            "translation_key", "title", "locale__language_code"
        )
        for key, title, _code in sorted(found, key=lambda item: item[2] != "en"):
            titles.setdefault(key, title)
    for row in rows:
        row["title"] = titles.get(row["key"], f"/{row['campaign']}")
        row["kind_label"] = ShareEvent.Kind(row["kind"]).label
    return rows


class SharesReportView(WagtailAdminTemplateMixin, TemplateView):
    template_name = "sharing/admin/shares.html"
    header_icon = "link"
    page_title = "Shares"

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        if not request.user.has_perm(PERMISSION):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_page_title(self) -> str:
        return self.page_title

    def rows(self) -> tuple[ReportFilter, list[dict[str, Any]]]:
        form = ReportFilter(self.request.GET or None)
        values = form.cleaned_data if form.is_valid() else {}
        language = values.get("language", "")
        return form, share_rows(values.get("start"), values.get("end"), language)

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        if request.GET.get("export") == "csv":
            _, rows = self.rows()
            response = HttpResponse(content_type="text/csv; charset=utf-8")
            response["Content-Disposition"] = 'attachment; filename="shares.csv"'
            writer = csv.writer(response, lineterminator="\n")
            writer.writerow(["Title", "Type", "Path", *CHANNELS, "total"])
            for row in rows:
                writer.writerow(
                    [row["title"], row["kind_label"], f"/{row['campaign']}"]
                    + [row[channel] for channel in CHANNELS]
                    + [row["total"]]
                )
            return response
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        form, rows = self.rows()
        query = self.request.GET.copy()
        query["export"] = "csv"
        context.update(
            form=form,
            rows=rows,
            totals={key: sum(row[key] for row in rows) for key in [*CHANNELS, "total"]},
            csv_query=query.urlencode(),
        )
        return context
