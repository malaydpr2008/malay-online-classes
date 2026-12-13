"""The side of the person who registers (slice 025): the open form, what they sent, their students.

Only `OpenInstituteView` answers without sign-in; it names no batch, no seat and no price.
"""

from __future__ import annotations

from typing import Any

from django.http import Http404, HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from . import attendance, documents, form, pages, registrations, services, slips
from .api import SetuView, _user
from .api_students import checked, typed_in
from .models import Course, Institute, Registration, StudentAccess
from .shapes import (
    CentreSerializer,
    JoinSerializer,
    MyRegistrationFormSerializer,
    MyRegistrationSerializer,
    MyStudentSerializer,
    OpenInstituteSerializer,
    SendSerializer,
    SentSerializer,
    SlipSerializer,
)

CONFLICT = OpenApiResponse(description="`code`: which rule said no")


def _institute(slug: str) -> Institute:
    institute = registrations.open_institute(slug)
    if institute is None:
        raise Http404
    return institute


class OpenInstituteView(SetuView):
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="setu_open_retrieve",
        tags=["setu"],
        responses={200: OpenInstituteSerializer, 404: OpenApiResponse(description="Not open")},
    )
    def get(self, request: Request, slug: str) -> Response:
        institute = _institute(slug)
        body = {
            "name": institute.name,
            "city": institute.city,
            "courses": Course.objects.of(institute).filter(in_form=True),
            "parts": form.described(institute),
            "agreement": {"en": form.AGREEMENT[0], "hi": form.AGREEMENT[1]},
            "page": pages.public(institute),
        }
        return Response(OpenInstituteSerializer(body).data)


class CentreView(SetuView):
    """Shreeji Tutorials' own centre while it is open (slice 026c); 404 otherwise."""

    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="setu_centre_retrieve",
        tags=["setu"],
        responses={200: CentreSerializer, 404: OpenApiResponse(description="No centre")},
    )
    def get(self, request: Request) -> Response:
        institute = services.brand_centre()
        if institute is None:
            raise Http404
        body = {"slug": institute.slug, "name": institute.name, "registration_open": True}
        return Response(CentreSerializer(body).data)


class SendView(SetuView):
    throttle_scope = "setu_apply"

    @extend_schema(
        operation_id="setu_open_register",
        tags=["setu"],
        request=SendSerializer,
        responses={201: SentSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str) -> Response:
        institute = _institute(slug)
        values = checked(SendSerializer, request.data)
        answers = form.read(institute, values["answers"], agreed=values["agreed"])
        row = registrations.send(
            institute,
            _user(request),
            answers,
            course=values["course"],
            for_self=values["for_self"],
            language=values["language"],
        )
        return Response(SentSerializer({"id": row.pk}).data, status=status.HTTP_201_CREATED)


def _mine(row: Registration) -> dict[str, Any]:
    return {
        "id": row.pk,
        "institute": row.institute.name,
        "slug": row.institute.slug,
        "name": row.student.name if row.student else row.name,
        "course_name": row.course.name,
        "status": row.status,
        "reason": row.reason,
        "sent": row.created_at,
        "paused": row.is_open and not row.institute.is_open,
    }


class MyRegistrationsView(SetuView):
    @extend_schema(
        operation_id="setu_my_registrations_list",
        tags=["setu"],
        responses=MyRegistrationSerializer(many=True),
    )
    def get(self, request: Request) -> Response:
        """What became a student is in `my/students/` and isn't repeated here."""
        rows = Registration.objects.held_by(_user(request)).exclude(status="accepted")
        return Response(MyRegistrationSerializer([_mine(row) for row in rows], many=True).data)


class MyRegistrationView(SetuView):
    def row(self, request: Request, pk: int) -> Registration:
        row = Registration.objects.held_by(_user(request)).filter(pk=pk).first()
        if row is None:
            raise Http404
        return row

    @extend_schema(
        operation_id="setu_my_registrations_retrieve",
        tags=["setu"],
        responses=MyRegistrationFormSerializer,
    )
    def get(self, request: Request, pk: int) -> Response:
        row = self.row(request, pk)
        body = {
            **_mine(row),
            "course": row.course_id,
            "for_self": row.for_self,
            "agreed": row.agreed_at is not None,
            "answers": typed_in(row),
        }
        return Response(MyRegistrationFormSerializer(body).data)

    @extend_schema(
        operation_id="setu_my_registrations_update",
        tags=["setu"],
        request=SendSerializer,
        responses={200: SentSerializer, 409: CONFLICT},
    )
    def put(self, request: Request, pk: int) -> Response:
        row = self.row(request, pk)
        values = checked(SendSerializer, request.data)
        answers = form.read(row.institute, values["answers"], agreed=values["agreed"], before=row)
        row = registrations.correct(
            row, answers, course=values["course"], for_self=values["for_self"]
        )
        return Response(SentSerializer({"id": row.pk}).data)

    @extend_schema(
        operation_id="setu_my_registrations_destroy",
        tags=["setu"],
        responses={204: None, 409: CONFLICT},
    )
    def delete(self, request: Request, pk: int) -> Response:
        registrations.take_back(self.row(request, pk))
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyStudentsView(SetuView):
    @extend_schema(
        operation_id="setu_my_students_list",
        tags=["setu"],
        responses=MyStudentSerializer(many=True),
    )
    def get(self, request: Request) -> Response:
        rows = []
        for access in StudentAccess.objects.held_by(_user(request)):
            student = access.student
            student.institute = access.institute
            rows.append(
                {
                    "institute": access.institute.name,
                    "phone": access.institute.phone,
                    "id": student.pk,
                    "name": student.name,
                    "number": student.number,
                    "relation": access.relation,
                    "status": student.status,
                    "course_name": student.course.name,
                    "batch": student.batch,
                    # slice 026: a short look; the whole student page is slice 030
                    "attendance": attendance.of_student(student),
                    "documents": documents.of_student(student),
                }
            )
        return Response(MyStudentSerializer(rows, many=True).data)


class MyDocumentPdfView(SetuView):
    """A paper of one's own student, for the family (slice 026 FR-010)."""

    @extend_schema(
        operation_id="setu_my_document_pdf",
        tags=["setu"],
        responses={(200, "application/pdf"): OpenApiTypes.BINARY},
    )
    def get(self, request: Request, pk: int, doc: int) -> HttpResponse:
        from . import pdf  # loads Pango

        row = documents.for_family(_user(request), pk, doc)
        if row is None:
            raise Http404
        response = HttpResponse(pdf.document(row), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{pdf.file_name(row)}"'
        return response


class JoinView(SetuView):
    """A joining slip. Looking at one counts too, so nobody can try out codes."""

    throttle_scope = "setu_join"

    def get_throttles(self) -> list[Any]:
        return [throttle() for throttle in self.throttle_classes]

    @extend_schema(
        operation_id="setu_join_retrieve",
        tags=["setu"],
        responses={200: SlipSerializer, 404: OpenApiResponse(description="Wrong, used or old")},
    )
    def get(self, request: Request, code: str) -> Response:
        found = slips.find(code)
        if found is None:
            raise Http404
        first = found.student.name.split()[0]
        return Response(SlipSerializer({"institute": found.institute.name, "name": first}).data)

    @extend_schema(
        operation_id="setu_join_create",
        tags=["setu"],
        request=JoinSerializer,
        responses={204: None, 409: CONFLICT},
    )
    def post(self, request: Request, code: str) -> Response:
        values = checked(JoinSerializer, request.data)
        slips.join(code, _user(request), values["relation"])
        return Response(status=status.HTTP_204_NO_CONTENT)
