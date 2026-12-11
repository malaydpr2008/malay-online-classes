"""`/api/v1/setu/institutes/{slug}/documents/…` and the receipt list (slice 026,
specs/026-vidya-setu-documents/contracts/api.md). The rules are in `documents`.

No answer here carries a sum of amounts, and the list carries no amount at all (FR-005, R9).
"""

from __future__ import annotations

from datetime import date
from typing import Any

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.request import Request
from rest_framework.response import Response

from . import documents, download
from .api import InstituteView, _name, _user
from .api_students import (
    CONFLICT,
    DESK,
    HEAD,
    PDF,
    OneStudent,
    _batches,
    checked,
    pick,
    sent_file,
)
from .models import IssuedDocument, Kind, Student
from .shapes import (
    CancelSerializer,
    CardsWriteSerializer,
    DocumentSerializer,
    DocumentSettingsSerializer,
    DocumentsSerializer,
    LetterWriteSerializer,
    MadeSerializer,
    ReceiptWriteSerializer,
)

PAGE = 50
# DRF's reasons → the codes the website has words for (`parts.tsx` KNOWN)
CODES = {
    "blank": "required",
    "null": "required",
    "max_length": "too_long",
    "invalid_choice": "choice",
}


def coded(serializer: type[serializers.Serializer], data: Any) -> dict[str, Any]:
    """As `checked`, with one code per field instead of a sentence."""
    asked = serializer(data=data)
    if asked.is_valid():
        values: dict[str, Any] = asked.validated_data
        return values
    errors = {}
    for name, found in asked.errors.items():
        code = (
            getattr(found[0], "code", "invalid") if isinstance(found, list) and found else "invalid"
        )
        if name == "rupees" and code != "required":
            code = "amount"
        elif name == "date" and code != "required":
            code = "receipt_date"
        elif name == "valid_until" and code != "required":
            code = "valid_until"
        errors[name] = [CODES.get(code, code)]
    raise serializers.ValidationError(errors)


def _date(row: IssuedDocument) -> str:
    return str(row.values.get("date", ""))


def _row(row: IssuedDocument) -> dict[str, Any]:
    values = row.values
    return {
        "id": row.pk,
        "kind": row.kind,
        "number": row.number,
        "date": _date(row),
        "name": values.get("received_from") or values.get("student_name", ""),
        "student": row.student_id,
        "cancelled": row.cancelled,
    }


def whole(row: IssuedDocument) -> dict[str, Any]:
    return {
        **_row(row),
        "language": row.language,
        "code": documents.shown_code(row.code),
        "values": row.values,
        "made_by": _name(row.made_by) if row.made_by else None,
        "made_at": row.made_at,
        "cancelled_at": row.cancelled_at,
        "cancelled_by": _name(row.cancelled_by) if row.cancelled_by else None,
        "reason": row.reason,
    }


class DocumentSettingsView(InstituteView):
    needs = {"GET": DESK, "PUT": HEAD}

    def _answer(self) -> Response:
        row = documents.settings_of(self.institute)
        body = {
            "signer_name": row.signer_name,
            "signer_title": row.signer_title,
            "receipt_note": row.receipt_note,
            "kinds": row.kinds,
        }
        return Response(DocumentSettingsSerializer(body).data)

    @extend_schema(
        operation_id="setu_documents_settings", tags=["setu"], responses=DocumentSettingsSerializer
    )
    def get(self, request: Request, slug: str) -> Response:
        return self._answer()

    @extend_schema(
        operation_id="setu_documents_settings_update",
        tags=["setu"],
        request=DocumentSettingsSerializer,
        responses=DocumentSettingsSerializer,
    )
    def put(self, request: Request, slug: str) -> Response:
        values = checked(DocumentSettingsSerializer, request.data)
        documents.save_settings(self.institute, _user(request), values)
        return self._answer()


class DocumentsView(InstituteView):
    needs = {"GET": DESK}

    @extend_schema(
        operation_id="setu_documents_list",
        tags=["setu"],
        parameters=[
            OpenApiParameter("kind", enum=Kind.values),
            OpenApiParameter("q", str, description="Name or number"),
            OpenApiParameter("month", str, description="YYYY-MM"),
            OpenApiParameter("cancelled", bool),
            OpenApiParameter("student", int),
            OpenApiParameter("page", int),
        ],
        responses=DocumentsSerializer,
    )
    def get(self, request: Request, slug: str) -> Response:
        asked = request.query_params
        rows = IssuedDocument.objects.of(self.institute)
        if asked.get("kind") in Kind.values:
            rows = rows.filter(kind=asked["kind"])
        if q := asked.get("q", "").strip().lower()[:100]:
            rows = rows.filter(search__contains=q)
        month = asked.get("month", "")
        if len(month) == 7 and month[:4].isdecimal() and month[5:].isdecimal():
            rows = rows.filter(values__date__startswith=month)
        if asked.get("cancelled") in ("true", "false"):
            rows = rows.filter(cancelled_at__isnull=asked["cancelled"] == "false")
        if asked.get("student", "").isdecimal():
            rows = rows.filter(student_id=int(asked["student"]))
        pages = max(1, -(-rows.count() // PAGE))
        wanted = asked.get("page", "1")
        page = min(max(1, int(wanted) if wanted.isdecimal() else 1), pages)
        shown = rows[(page - 1) * PAGE : page * PAGE]
        body = {"pages": pages, "rows": [_row(row) for row in shown]}
        return Response(DocumentsSerializer(body).data)


class ReceiptsView(InstituteView):
    needs = {"POST": DESK}

    @extend_schema(
        operation_id="setu_receipts_create",
        tags=["setu"],
        request=ReceiptWriteSerializer,
        responses={201: MadeSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str) -> Response:
        values = coded(ReceiptWriteSerializer, request.data)
        student = None
        if values["student"] is not None:
            student = pick(Student.objects.of(self.institute), values["student"])
        day: date | None = values.get("date")
        if day is not None and not documents.date_allowed(day):
            raise serializers.ValidationError({"date": ["receipt_date"]})
        row = documents.make_receipt(
            self.institute,
            _user(request),
            received_from=values["received_from"],
            purpose=values["purpose"],
            rupees=values["rupees"],
            way=values["way"],
            reference=values["reference"],
            language=values["language"],
            day=day,
            student=student,
        )
        body = {"id": row.pk, "number": row.number}
        return Response(MadeSerializer(body).data, status=status.HTTP_201_CREATED)


class StudentDocumentView(OneStudent):
    """`students/{id}/documents/{kind}/`: a letter or a card for one student (slice 026 US4)."""

    needs = {"POST": DESK}
    kind = Kind.ADMISSION

    def made(self, request: Request, pk: int) -> Response:
        student = self.student(pk)
        values = coded(LetterWriteSerializer, request.data)
        language = values.get("language") or student.language
        by = _user(request)
        if self.kind == Kind.ADMISSION:
            row = documents.make_admission(
                self.institute, by, student, language, values.get("start")
            )
        elif self.kind == Kind.STUDIES:
            row = documents.make_studies(self.institute, by, student, language, values["purpose"])
        else:
            row = documents.make_card(
                self.institute, by, student, language, values.get("valid_until")
            )
        body = {"id": row.pk, "number": row.number}
        return Response(MadeSerializer(body).data, status=status.HTTP_201_CREATED)


MADE = {201: MadeSerializer, 409: CONFLICT}


class AdmissionView(StudentDocumentView):
    kind = Kind.ADMISSION

    @extend_schema(operation_id="setu_students_admission_create", tags=["setu"],
                   request=LetterWriteSerializer, responses=MADE)  # fmt: skip
    def post(self, request: Request, slug: str, pk: int) -> Response:
        return self.made(request, pk)


class StudiesView(StudentDocumentView):
    kind = Kind.STUDIES

    @extend_schema(operation_id="setu_students_studies_create", tags=["setu"],
                   request=LetterWriteSerializer, responses=MADE)  # fmt: skip
    def post(self, request: Request, slug: str, pk: int) -> Response:
        return self.made(request, pk)


class CardView(StudentDocumentView):
    kind = Kind.CARD

    @extend_schema(operation_id="setu_students_card_create", tags=["setu"],
                   request=LetterWriteSerializer, responses=MADE)  # fmt: skip
    def post(self, request: Request, slug: str, pk: int) -> Response:
        return self.made(request, pk)


class BatchCardsView(InstituteView):
    """`batches/{id}/cards/`: a new card for every active student, on A4 sheets to cut (R7)."""

    needs = {"POST": DESK}

    @extend_schema(
        operation_id="setu_batches_cards",
        tags=["setu"],
        request=CardsWriteSerializer,
        responses={(200, "application/pdf"): OpenApiTypes.BINARY, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str, pk: int) -> HttpResponse:
        from . import pdf  # loads Pango

        batch = pick(_batches(self), pk)
        values = coded(CardsWriteSerializer, request.data)
        rows = documents.make_cards(
            self.institute, _user(request), batch, values["language"], values.get("valid_until")
        )
        return sent_file(pdf.cards(rows, sheet=True), "application/pdf", f"cards-{batch.pk}.pdf")


class OneDocument(InstituteView):
    def document(self, pk: int) -> IssuedDocument:
        rows = IssuedDocument.objects.of(self.institute).select_related("made_by", "cancelled_by")
        row = pick(rows, pk)
        row.institute = self.institute
        return row


class DocumentView(OneDocument):
    needs = {"GET": DESK}

    @extend_schema(
        operation_id="setu_documents_retrieve", tags=["setu"], responses=DocumentSerializer
    )
    def get(self, request: Request, slug: str, pk: int) -> Response:
        return Response(DocumentSerializer(whole(self.document(pk))).data)


class DocumentPdfView(OneDocument):
    needs = {"GET": DESK}

    @extend_schema(operation_id="setu_documents_pdf", tags=["setu"], responses=PDF)
    def get(self, request: Request, slug: str, pk: int) -> HttpResponse:
        from . import pdf  # loads Pango

        row = self.document(pk)
        made = pdf.document(row)
        return sent_file(made, "application/pdf", pdf.file_name(row))


class DocumentCancelView(OneDocument):
    needs = {"POST": HEAD}

    @extend_schema(
        operation_id="setu_documents_cancel",
        tags=["setu"],
        request=CancelSerializer,
        responses={200: DocumentSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str, pk: int) -> Response:
        row = self.document(pk)  # another institute's number: 404 before anything is read
        values = checked(CancelSerializer, request.data)
        documents.cancel(row, _user(request), values["reason"])
        return Response(DocumentSerializer(whole(self.document(pk))).data)


class ReceiptsFileView(InstituteView):
    needs = {"GET": HEAD}

    @extend_schema(
        operation_id="setu_receipts_download",
        tags=["setu"],
        parameters=[
            OpenApiParameter("from", OpenApiTypes.DATE),
            OpenApiParameter("to", OpenApiTypes.DATE),
            OpenApiParameter("language", enum=["en", "hi"]),
        ],
        responses={(200, "text/csv"): OpenApiTypes.BINARY},
    )
    def get(self, request: Request, slug: str) -> HttpResponse:
        """Receipts as rows for Excel; each download is written down for the heads."""
        asked = request.query_params

        def day(name: str) -> date | None:
            try:
                return date.fromisoformat(asked.get(name, ""))
            except ValueError:
                return None

        language = asked.get("language") if asked.get("language") in ("en", "hi") else "en"
        made = download.receipts_file(
            self.institute, _user(request), str(language), day("from"), day("to")
        )
        return sent_file(made, "text/csv; charset=utf-8", "receipts.csv")
