"""`/api/v1/setu/institutes/{slug}/today/` and a batch's days (slice 026 delivery B,
specs/026-vidya-setu-documents/contracts/api.md). The rules are in `attendance`.

A teacher reaches only their own batches: another batch answers 404, as if it didn't exist.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from django.http import Http404, HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.request import Request
from rest_framework.response import Response

from . import attendance
from .api import InstituteView, _name, _user
from .api_students import CONFLICT, DESK, DESK_AND_TEACHER, HEAD, PDF, checked, sent_file
from .download import harmless
from .form import today
from .models import Batch, ClassDay, ClassDayLog, Record, StudentPaper
from .services import _note
from .shapes import DayLogSerializer, DaySerializer, DayWriteSerializer, TodaySerializer

MONTH = OpenApiParameter("month", str, description="YYYY-MM; this month when left out")


def _batch(batch: Batch) -> dict[str, Any]:
    return {
        "id": batch.pk,
        "name": batch.name,
        "course_name": batch.course.name,
        "starts": batch.starts,
        "ends": batch.ends,
        "room": batch.room,
    }


def _month(asked: str) -> tuple[int, int]:
    try:
        year, month = (int(part) for part in asked.split("-"))
        date(year, month, 1)
    except ValueError:
        now = today()
        return now.year, now.month
    return year, month


class OneBatch(InstituteView):
    def batch(self, pk: int) -> Batch:
        batch = attendance.batches_for(self.institute, self.person).filter(pk=pk).first()
        if batch is None:
            raise Http404
        batch.institute = self.institute
        return batch

    def _day(self, pk: int, day: str) -> tuple[Batch, date]:
        try:
            when = date.fromisoformat(day)
        except ValueError:
            raise Http404 from None
        return self.batch(pk), when


class TodayView(InstituteView):
    needs = {"GET": DESK_AND_TEACHER}

    @extend_schema(operation_id="setu_today", tags=["setu"], responses=TodaySerializer)
    def get(self, request: Request, slug: str) -> Response:
        rows = [
            {
                "batch": _batch(row.batch),
                "students": row.students,
                "marked": row.marked,
                "absent": row.absent,
            }
            for row in attendance.today_for(self.institute, self.person)
        ]
        return Response(TodaySerializer({"date": today(), "rows": rows}).data)


class DayView(OneBatch):
    needs = {"GET": DESK_AND_TEACHER, "PUT": DESK_AND_TEACHER}

    def _answer(self, found: attendance.Day) -> Response:
        photos = dict(
            StudentPaper.objects.of(self.institute)
            .filter(kind="photo", student__in=[line.student.pk for line in found.lines])
            .values_list("student_id", "pk")
        )
        saved = found.saved
        body = {
            "batch": _batch(found.batch),
            "date": found.day,
            "students": [
                {
                    "id": line.student.pk,
                    "number": line.student.number,
                    "name": line.student.name,
                    "photo": photos.get(line.student.pk),
                    "present": line.present,
                }
                for line in found.lines
            ],
            "saved_by": _name(saved.saved_by) if saved and saved.saved_by else None,
            "saved_at": saved.saved_at if saved else None,
            "closed": attendance.closed_for(self.person, found.day),
        }
        return Response(DaySerializer(body).data)

    @extend_schema(operation_id="setu_day_retrieve", tags=["setu"], responses=DaySerializer)
    def get(self, request: Request, slug: str, pk: int, day: str) -> Response:
        batch, when = self._day(pk, day)
        return self._answer(attendance.day_of(batch, when))

    @extend_schema(
        operation_id="setu_day_save",
        tags=["setu"],
        request=DayWriteSerializer,
        responses={200: DaySerializer, 409: CONFLICT},
    )
    def put(self, request: Request, slug: str, pk: int, day: str) -> Response:
        batch, when = self._day(pk, day)
        values = checked(DayWriteSerializer, request.data)
        return self._answer(attendance.save_day(batch, when, self.person, values["absent"]))


class DayLogView(OneBatch):
    needs = {"GET": DESK}

    @extend_schema(
        operation_id="setu_day_log", tags=["setu"], responses=DayLogSerializer(many=True)
    )
    def get(self, request: Request, slug: str, pk: int, day: str) -> Response:
        batch, when = self._day(pk, day)
        saved = ClassDay.objects.of(self.institute).filter(batch=batch, day=when).first()
        rows = (
            ClassDayLog.objects.of(self.institute).filter(class_day=saved).select_related("by")
            if saved
            else []
        )
        body = [
            {
                "by": _name(row.by) if row.by else None,
                "at": row.created_at,
                "absent": row.absent,
                "changed": row.changed,
            }
            for row in rows
        ]
        return Response(DayLogSerializer(body, many=True).data)


class SheetPdfView(OneBatch):
    needs = {"GET": DESK_AND_TEACHER}

    @extend_schema(
        operation_id="setu_attendance_pdf",
        tags=["setu"],
        parameters=[MONTH, OpenApiParameter("language", enum=["en", "hi"])],
        responses=PDF,
    )
    def get(self, request: Request, slug: str, pk: int) -> HttpResponse:
        from . import pdf  # loads Pango

        asked = request.query_params
        year, month = _month(asked.get("month", ""))
        language = "hi" if asked.get("language") == "hi" else "en"
        sheet = attendance.month_of(self.batch(pk), year, month)
        made = pdf.attendance_sheet(sheet, year, month, language)
        return sent_file(made, "application/pdf", f"attendance-{year}-{month:02}.pdf")


class SheetFileView(OneBatch):
    needs = {"GET": HEAD}

    @extend_schema(
        operation_id="setu_attendance_download",
        tags=["setu"],
        parameters=[MONTH],
        responses={(200, "text/csv"): OpenApiTypes.BINARY},
    )
    def get(self, request: Request, slug: str, pk: int) -> HttpResponse:
        """One month of a batch as rows for Excel: P, A or empty; written down for the heads."""
        year, month = _month(request.query_params.get("month", ""))
        sheet = attendance.month_of(self.batch(pk), year, month)
        out = io.StringIO()
        rows = csv.writer(out)
        rows.writerow(["Number", "Name", *(day.isoformat() for day in sheet.days), "Present"])
        for student, cells, present in sheet.rows:
            marks = ["" if cell is None else "P" if cell else "A" for cell in cells]
            rows.writerow([harmless(student.number), harmless(student.name), *marks, present])
        _note(
            self.institute,
            Record.Action.ATTENDANCE_DOWNLOADED,
            _user(request),
            name=sheet.batch.name,
            month=f"{year}-{month:02}",
        )
        return sent_file(
            out.getvalue().encode("utf-8-sig"), "text/csv; charset=utf-8", "attendance.csv"
        )
