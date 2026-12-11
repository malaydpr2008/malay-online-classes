"""`/api/v1/setu/institutes/{slug}/…` for courses, batches, the form, registrations and students
(specs/025-vidya-setu-students/contracts/api.md). Every view is an `InstituteView`; every rule is in
`courses`, `registrations` and `students`, and a rule that says no answers by itself (`SetuView`).
"""

from __future__ import annotations

from typing import Any

from django.db.models import Count, Model, QuerySet
from django.http import Http404, HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.parsers import MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response

from . import courses, download, form, papers, registrations, slips, student_papers, students
from .api import InstituteView, _name, _user
from .models import (
    Batch,
    Course,
    Registration,
    Role,
    Student,
    StudentAccess,
    StudentLog,
    StudentPaper,
)
from .shapes import (
    AddSerializer,
    BatchSerializer,
    BatchWriteSerializer,
    ClassmateSerializer,
    CourseSerializer,
    FormSerializer,
    FormWriteSerializer,
    ReasonSerializer,
    RegistrationSerializer,
    RegistrationsSerializer,
    SeatSerializer,
    StudentLogSerializer,
    StudentPaperFormSerializer,
    StudentPaperSerializer,
    StudentSerializer,
    StudentsSerializer,
    StudentWriteSerializer,
)

HEAD = {Role.HEAD.value}
DESK = {Role.HEAD.value, Role.FRONT_DESK.value}
DESK_AND_TEACHER = {*DESK, Role.TEACHER.value}
PAGE = 50
REGISTRATIONS_SHOWN = 200
LOG_SHOWN = 100
CONFLICT = OpenApiResponse(description="`code`: which rule said no")
PDF = {(200, "application/pdf"): OpenApiTypes.BINARY}
LANGUAGE = OpenApiParameter("language", enum=["en", "hi"])


def sent_file(content: bytes, kind: str, name: str) -> HttpResponse:
    """A photo opens; everything else is only ever downloaded."""
    response = HttpResponse(content, content_type=kind)
    how = "inline" if kind == "image/jpeg" else "attachment"
    response["Content-Disposition"] = f'{how}; filename="{name}"'
    response["X-Content-Type-Options"] = "nosniff"
    return response


def language_of(request: Request, otherwise: str) -> str:
    asked = request.query_params.get("language", "")
    return asked if asked in ("en", "hi") else otherwise


def pick[Row: Model](rows: QuerySet[Row], pk: int) -> Row:
    """One row of this institute, or 404."""
    row = rows.filter(pk=pk).first()
    if row is None:
        raise Http404
    return row


def checked(serializer: type[serializers.Serializer], data: Any, **more: Any) -> dict[str, Any]:
    asked = serializer(data=data, **more)
    asked.is_valid(raise_exception=True)
    values: dict[str, Any] = asked.validated_data
    return values


# ── Rows as they travel ──────────────────────────────────────────────────────────────────────


def typed_in(row: Registration | Student) -> dict[str, Any]:
    """The form's answers again, as the form sends them."""
    born = row.born.isoformat() if row.born else ""
    return {"name": row.name, "born": born, "phone": row.phone, **row.details}


def _batch(batch: Batch, taken: dict[int, int]) -> dict[str, Any]:
    teacher = batch.teacher
    return {
        "id": batch.pk,
        "name": batch.name,
        "course": batch.course_id,
        "course_name": batch.course.name,
        "days": batch.days,
        "starts": batch.starts,
        "ends": batch.ends,
        "room": batch.room,
        "teacher": {"id": teacher.pk, "name": _name(teacher.user)} if teacher else None,
        "seats": batch.seats,
        "taken": taken.get(batch.pk, 0),
        "closed": batch.closed,
    }


def _registration(row: Registration) -> dict[str, Any]:
    return {
        "id": row.pk,
        "name": row.student.name if row.student else row.name,
        "course_name": row.course.name,
        "status": row.status,
        "forgotten": row.is_forgotten,
        "sent": row.created_at,
        "student": row.student_id,
    }


def _student(student: Student) -> dict[str, Any]:
    return {
        "id": student.pk,
        "number": student.number,
        "name": student.name,
        "phone": student.phone,
        "course_name": student.course.name,
        "batch_name": student.batch.name if student.batch else None,
        "status": student.status,
    }


def _whole_student(student: Student) -> dict[str, Any]:
    accounts = StudentAccess.objects.of(student.institute).filter(student=student)
    kept = StudentPaper.objects.of(student.institute).filter(student=student)
    return {
        **_student(student),
        "course": student.course_id,
        "batch": student.batch_id,
        "answers": typed_in(student),
        "age": form.age(student.born, form.today()),
        "agreed_name": student.agreed_name,
        "agreed_at": student.agreed_at,
        "since": student.created_at,
        "accounts": [
            {
                "id": access.pk,
                "name": _name(access.user),
                "email": access.user.email,
                "relation": access.relation,
            }
            for access in accounts.select_related("user")
        ],
        "papers": list(kept.values("id", "kind", "name", "type")),
    }


# ── Courses, batches, the form ───────────────────────────────────────────────────────────────


class CoursesView(InstituteView):
    needs = {"GET": DESK, "POST": DESK}

    @extend_schema(
        operation_id="setu_courses_list", tags=["setu"], responses=CourseSerializer(many=True)
    )
    def get(self, request: Request, slug: str) -> Response:
        rows = Course.objects.of(self.institute)
        return Response(CourseSerializer(rows, many=True).data)

    @extend_schema(
        operation_id="setu_courses_create",
        tags=["setu"],
        request=CourseSerializer,
        responses={201: CourseSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str) -> Response:
        values = checked(CourseSerializer, request.data)
        course = courses.save_course(self.institute, _user(request), values)
        return Response(CourseSerializer(course).data, status=status.HTTP_201_CREATED)


class CourseView(InstituteView):
    needs = {"PATCH": DESK, "DELETE": DESK}

    @extend_schema(
        operation_id="setu_courses_update",
        tags=["setu"],
        request=CourseSerializer,
        responses={200: CourseSerializer, 409: CONFLICT},
    )
    def patch(self, request: Request, slug: str, pk: int) -> Response:
        course = pick(Course.objects.of(self.institute), pk)
        values = checked(CourseSerializer, request.data, partial=True)
        course = courses.save_course(self.institute, _user(request), values, course)
        return Response(CourseSerializer(course).data)

    @extend_schema(
        operation_id="setu_courses_destroy", tags=["setu"], responses={204: None, 409: CONFLICT}
    )
    def delete(self, request: Request, slug: str, pk: int) -> Response:
        courses.delete_course(pick(Course.objects.of(self.institute), pk), _user(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


def _batches(view: InstituteView) -> QuerySet[Batch]:
    """All for the desk; for a teacher only their own."""
    rows: QuerySet[Batch] = Batch.objects.of(view.institute).select_related(
        "course", "teacher__user"
    )
    return rows if DESK & set(view.person.roles) else rows.filter(teacher=view.person)


class BatchesView(InstituteView):
    needs = {"GET": DESK_AND_TEACHER, "POST": DESK}

    @extend_schema(
        operation_id="setu_batches_list", tags=["setu"], responses=BatchSerializer(many=True)
    )
    def get(self, request: Request, slug: str) -> Response:
        taken = courses.taken(self.institute)
        rows = [_batch(batch, taken) for batch in _batches(self)]
        return Response(BatchSerializer(rows, many=True).data)

    @extend_schema(
        operation_id="setu_batches_create",
        tags=["setu"],
        request=BatchWriteSerializer,
        responses={201: BatchSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str) -> Response:
        values = checked(BatchWriteSerializer, request.data)
        batch = courses.save_batch(self.institute, _user(request), values)
        return Response(BatchSerializer(_batch(batch, {})).data, status=status.HTTP_201_CREATED)


class BatchView(InstituteView):
    needs = {"PATCH": DESK, "DELETE": DESK}

    @extend_schema(
        operation_id="setu_batches_update",
        tags=["setu"],
        request=BatchWriteSerializer,
        responses={200: BatchSerializer, 409: CONFLICT},
    )
    def patch(self, request: Request, slug: str, pk: int) -> Response:
        batch = pick(_batches(self), pk)
        values = checked(BatchWriteSerializer, request.data, partial=True)
        batch = courses.save_batch(self.institute, _user(request), values, batch)
        return Response(BatchSerializer(_batch(batch, courses.taken(self.institute))).data)

    @extend_schema(
        operation_id="setu_batches_destroy", tags=["setu"], responses={204: None, 409: CONFLICT}
    )
    def delete(self, request: Request, slug: str, pk: int) -> Response:
        courses.delete_batch(pick(_batches(self), pk), _user(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class BatchStudentsView(InstituteView):
    needs = {"GET": DESK_AND_TEACHER}

    @extend_schema(
        operation_id="setu_batches_students",
        tags=["setu"],
        responses=ClassmateSerializer(many=True),
    )
    def get(self, request: Request, slug: str, pk: int) -> Response:
        batch = pick(_batches(self), pk)
        photos = dict(_photos(batch).values_list("student", "pk"))
        found = Student.objects.of(self.institute).filter(batch=batch, status="active")
        rows = [
            {"number": row.number, "name": row.name, "photo": photos.get(row.pk)} for row in found
        ]
        return Response(ClassmateSerializer(rows, many=True).data)


def _photos(batch: Batch) -> QuerySet[StudentPaper]:
    """Of the batch's active students only."""
    rows: QuerySet[StudentPaper] = StudentPaper.objects.of(batch.institute)
    return rows.filter(kind="photo", student__batch=batch, student__status="active")


class BatchPhotoView(InstituteView):
    needs = {"GET": DESK_AND_TEACHER}

    @extend_schema(
        operation_id="setu_batches_photo",
        tags=["setu"],
        responses={(200, "image/jpeg"): OpenApiTypes.BINARY},
    )
    def get(self, request: Request, slug: str, pk: int, paper: int) -> HttpResponse:
        photo = pick(_photos(pick(_batches(self), pk)), paper)
        return sent_file(bytes(photo.content), photo.type, "photo.jpg")


class FormPdfView(InstituteView):
    needs = {"GET": DESK}

    @extend_schema(
        operation_id="setu_form_pdf", tags=["setu"], parameters=[LANGUAGE], responses=PDF
    )
    def get(self, request: Request, slug: str) -> HttpResponse:
        """The empty form, to fill in by hand."""
        from . import pdf  # loads Pango

        language = language_of(request, "hi")
        made = pdf.registration_form(self.institute, language)
        return sent_file(made, "application/pdf", f"form-{language}.pdf")


class FormView(InstituteView):
    needs = {"GET": DESK, "PUT": HEAD}

    def _answer(self) -> Response:
        row = form.choices_of(self.institute)
        body = {
            "parts": form.described(self.institute),
            "agreement": {"en": form.AGREEMENT[0], "hi": form.AGREEMENT[1]},
            "everything": form.as_sent(form.PARTS),
            "can_hide": sorted(form.CAN_HIDE),
            "hidden": row.hidden,
            "questions": row.questions,
        }
        return Response(FormSerializer(body).data)

    @extend_schema(operation_id="setu_form_retrieve", tags=["setu"], responses=FormSerializer)
    def get(self, request: Request, slug: str) -> Response:
        return self._answer()

    @extend_schema(
        operation_id="setu_form_update",
        tags=["setu"],
        request=FormWriteSerializer,
        responses=FormSerializer,
    )
    def put(self, request: Request, slug: str) -> Response:
        values = checked(FormWriteSerializer, request.data)
        courses.change_form(self.institute, _user(request), values["hidden"], values["questions"])
        return self._answer()


# ── Registrations ────────────────────────────────────────────────────────────────────────────


class RegistrationsView(InstituteView):
    needs = {"GET": DESK}

    @extend_schema(
        operation_id="setu_registrations_list",
        tags=["setu"],
        parameters=[OpenApiParameter("status", enum=Registration.Status.values)],
        responses=RegistrationsSerializer,
    )
    def get(self, request: Request, slug: str) -> Response:
        """Without `status`: everything undecided, the forgotten ones first."""
        rows = Registration.objects.of(self.institute).select_related("course", "student")
        counts = dict.fromkeys(Registration.Status.values, 0)
        counted = rows.order_by().values("status").annotate(n=Count("pk"))
        counts.update({row["status"]: row["n"] for row in counted})
        wanted = request.query_params.get("status")
        rows = rows.filter(status=wanted) if wanted in counts else rows.undecided()
        shown = sorted(rows[:REGISTRATIONS_SHOWN], key=lambda row: not row.is_forgotten)
        body = {"counts": counts, "rows": [_registration(row) for row in shown]}
        return Response(RegistrationsSerializer(body).data)


class OneRegistration(InstituteView):
    def row(self, pk: int) -> Registration:
        rows = Registration.objects.of(self.institute)
        row = pick(rows.select_related("course", "student", "sent_by"), pk)
        row.institute = self.institute
        return row

    def whole(self, row: Registration) -> Response:
        body = {
            **_registration(row),
            "course": row.course_id,
            "answers": typed_in(row),
            "age": form.age(row.born, form.today()) if row.born else None,
            "for_self": row.for_self,
            "sender": _name(row.sent_by) if row.sent_by else None,
            "agreed_name": row.agreed_name,
            "agreed_at": row.agreed_at,
            "reason": row.reason,
            "same_child": registrations.same_child(row) if row.is_open else [],
        }
        return Response(RegistrationSerializer(body).data)


class RegistrationView(OneRegistration):
    needs = {"GET": DESK}

    @extend_schema(
        operation_id="setu_registrations_retrieve", tags=["setu"], responses=RegistrationSerializer
    )
    def get(self, request: Request, slug: str, pk: int) -> Response:
        row = self.row(pk)
        registrations.opened(row)
        return self.whole(row)


class RegistrationContactView(OneRegistration):
    needs = {"POST": DESK}

    @extend_schema(
        operation_id="setu_registrations_contact",
        tags=["setu"],
        request=None,
        responses={200: RegistrationSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str, pk: int) -> Response:
        registrations.mark(self.row(pk), _user(request), Registration.Status.CONTACT)
        return self.whole(self.row(pk))


class RegistrationWaitingView(OneRegistration):
    needs = {"POST": DESK}

    @extend_schema(
        operation_id="setu_registrations_waiting",
        tags=["setu"],
        request=None,
        responses={200: RegistrationSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str, pk: int) -> Response:
        registrations.mark(self.row(pk), _user(request), Registration.Status.WAITING)
        return self.whole(self.row(pk))


class RegistrationDeclineView(OneRegistration):
    needs = {"POST": DESK}

    @extend_schema(
        operation_id="setu_registrations_decline",
        tags=["setu"],
        request=ReasonSerializer,
        responses={200: RegistrationSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str, pk: int) -> Response:
        row = self.row(pk)
        values = checked(ReasonSerializer, request.data)
        registrations.decline(row, _user(request), values["reason"])
        return self.whole(self.row(pk))


class RegistrationAcceptView(OneRegistration):
    needs = {"POST": DESK}

    @extend_schema(
        operation_id="setu_registrations_accept",
        tags=["setu"],
        request=SeatSerializer,
        responses={200: StudentSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str, pk: int) -> Response:
        row = self.row(pk)
        values = checked(SeatSerializer, request.data)
        student = registrations.accept(row, _user(request), **values)
        return Response(StudentSerializer(_whole_student(student)).data)


# ── Students ─────────────────────────────────────────────────────────────────────────────────


class StudentsView(InstituteView):
    needs = {"GET": DESK, "POST": DESK}

    @extend_schema(
        operation_id="setu_students_list",
        tags=["setu"],
        parameters=[
            OpenApiParameter("q", str),
            OpenApiParameter("course", int),
            OpenApiParameter("batch", int),
            OpenApiParameter("status", enum=Student.Status.values),
            OpenApiParameter("page", int),
        ],
        responses=StudentsSerializer,
    )
    def get(self, request: Request, slug: str) -> Response:
        asked = request.query_params
        rows = students.find(self.institute, asked.get("q", "")[:100])
        rows = rows.filter(status=asked.get("status") or Student.Status.ACTIVE)
        for key in ("course", "batch"):
            if asked.get(key, "").isdecimal():
                rows = rows.filter(**{f"{key}_id": int(asked[key])})
        total = rows.count()
        pages = max(1, -(-total // PAGE))
        wanted = asked.get("page", "1")
        page = min(max(1, int(wanted) if wanted.isdecimal() else 1), pages)
        shown = rows.select_related("course", "batch")[(page - 1) * PAGE : page * PAGE]
        body = {"total": total, "pages": pages, "rows": [_student(row) for row in shown]}
        return Response(StudentsSerializer(body).data)

    @extend_schema(
        operation_id="setu_students_create",
        tags=["setu"],
        request=AddSerializer,
        responses={201: StudentSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str) -> Response:
        values = checked(AddSerializer, request.data)
        answers = form.read(self.institute, values["answers"], agreed=values["agreed"])
        student = students.add(
            self.institute,
            _user(request),
            answers,
            course=values["course"],
            batch=values["batch"],
            full_ok=values["full_ok"],
            language=values["language"],
        )
        return Response(
            StudentSerializer(_whole_student(student)).data, status=status.HTTP_201_CREATED
        )


class OneStudent(InstituteView):
    def student(self, pk: int) -> Student:
        rows = Student.objects.of(self.institute).select_related("course", "batch")
        student = pick(rows, pk)
        student.institute = self.institute
        return student


class StudentView(OneStudent):
    needs = {"GET": DESK, "PATCH": DESK, "DELETE": HEAD}

    @extend_schema(
        operation_id="setu_students_retrieve", tags=["setu"], responses=StudentSerializer
    )
    def get(self, request: Request, slug: str, pk: int) -> Response:
        student = self.student(pk)
        students.looked_at(student, _user(request))
        return Response(StudentSerializer(_whole_student(student)).data)

    @extend_schema(
        operation_id="setu_students_update",
        tags=["setu"],
        request=StudentWriteSerializer,
        responses={200: StudentSerializer, 409: CONFLICT},
    )
    def patch(self, request: Request, slug: str, pk: int) -> Response:
        student, user = self.student(pk), _user(request)
        values = checked(StudentWriteSerializer, request.data)
        if "answers" in values:
            answers = form.read(
                self.institute, values["answers"], agreed=values["agreed"], before=student
            )
            student = students.change(student, user, answers)
        if "seat" in values:
            student = students.move(student, user, **values["seat"])
        if "left" in values:
            student = students.set_left(student, user, values["left"])
        return Response(StudentSerializer(_whole_student(student)).data)

    @extend_schema(
        operation_id="setu_students_destroy",
        tags=["setu"],
        parameters=[OpenApiParameter("reason", str, required=True)],
        responses={204: None, 409: CONFLICT},
    )
    def delete(self, request: Request, slug: str, pk: int) -> Response:
        reason = request.query_params.get("reason", "").strip()[:500]
        students.delete(self.student(pk), _user(request), reason)
        return Response(status=status.HTTP_204_NO_CONTENT)


class StudentAccessView(InstituteView):
    needs = {"DELETE": DESK}

    @extend_schema(operation_id="setu_students_disconnect", tags=["setu"], responses={204: None})
    def delete(self, request: Request, slug: str, pk: int, access: int) -> Response:
        rows = StudentAccess.objects.of(self.institute).filter(student=pk)
        row = pick(rows.select_related("student__institute"), access)
        students.disconnect(row, _user(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class StudentLogView(InstituteView):
    needs = {"GET": HEAD}

    @extend_schema(
        operation_id="setu_students_log",
        tags=["setu"],
        responses=StudentLogSerializer(many=True),
    )
    def get(self, request: Request, slug: str, pk: int) -> Response:
        student = pick(Student.objects.of(self.institute), pk)
        found = StudentLog.objects.of(self.institute).filter(student=student).select_related("by")
        rows = [
            {
                "action": row.action,
                "by": _name(row.by) if row.by else None,
                "detail": row.detail,
                "at": row.created_at,
            }
            for row in found[:LOG_SHOWN]
        ]
        return Response(StudentLogSerializer(rows, many=True).data)


# ── Slips, papers, files (delivery A2) ───────────────────────────────────────────────────────


class SlipView(OneStudent):
    needs = {"POST": DESK}

    @extend_schema(
        operation_id="setu_students_slip",
        tags=["setu"],
        parameters=[LANGUAGE],
        request=None,
        responses=PDF,
    )
    def post(self, request: Request, slug: str, pk: int) -> HttpResponse:
        """The only time the code is shown. The slip before it stops working."""
        from . import pdf  # loads Pango

        student = self.student(pk)
        row, code = slips.make(student, _user(request))
        language = language_of(request, student.language)
        made = pdf.slip(student, slips.shown(code), row.expires_at, language)
        return sent_file(made, "application/pdf", f"slip-{student.number}.pdf")


class StudentFormView(OneStudent):
    needs = {"GET": DESK}

    @extend_schema(
        operation_id="setu_students_form", tags=["setu"], parameters=[LANGUAGE], responses=PDF
    )
    def get(self, request: Request, slug: str, pk: int) -> HttpResponse:
        from . import pdf  # loads Pango

        student = self.student(pk)
        students.looked_at(student, _user(request))
        made = pdf.registration_form(
            self.institute,
            language_of(request, student.language),
            student=student,
            answers=typed_in(student),
            photo=student_papers.photo_of(student),
        )
        return sent_file(made, "application/pdf", f"form-{student.number}.pdf")


class StudentPapersView(OneStudent):
    needs = {"POST": DESK}
    parser_classes = [MultiPartParser]

    @extend_schema(
        operation_id="setu_students_papers_create",
        tags=["setu"],
        request={"multipart/form-data": StudentPaperFormSerializer},
        responses={201: StudentPaperSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str, pk: int) -> Response:
        student = self.student(pk)
        values = checked(StudentPaperFormSerializer, request.data)
        try:
            paper = student_papers.add(
                student, _user(request), values["kind"], values["name"], values["file"]
            )
        except papers.BadPaper as error:
            raise serializers.ValidationError({"file": [str(error)]}) from None
        return Response(StudentPaperSerializer(paper).data, status=status.HTTP_201_CREATED)


class StudentPaperView(InstituteView):
    needs = {"GET": DESK, "DELETE": DESK}

    def paper(self, pk: int, paper: int) -> StudentPaper:
        rows = StudentPaper.objects.of(self.institute).filter(student=pk)
        return pick(rows.select_related("student__institute"), paper)

    @extend_schema(
        operation_id="setu_students_papers_retrieve",
        tags=["setu"],
        responses={
            (200, "image/jpeg"): OpenApiTypes.BINARY,
            (200, "application/pdf"): OpenApiTypes.BINARY,
        },
    )
    def get(self, request: Request, slug: str, pk: int, paper: int) -> HttpResponse:
        row = self.paper(pk, paper)
        students.looked_at(row.student, _user(request))
        ending = "jpg" if row.type == "image/jpeg" else "pdf"
        return sent_file(bytes(row.content), row.type, f"paper-{row.pk}.{ending}")

    @extend_schema(
        operation_id="setu_students_papers_destroy", tags=["setu"], responses={204: None}
    )
    def delete(self, request: Request, slug: str, pk: int, paper: int) -> Response:
        student_papers.remove(self.paper(pk, paper), _user(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class DownloadView(InstituteView):
    needs = {"GET": HEAD}

    @extend_schema(
        operation_id="setu_students_download",
        tags=["setu"],
        parameters=[LANGUAGE],
        responses={(200, "text/csv"): OpenApiTypes.BINARY},
    )
    def get(self, request: Request, slug: str) -> HttpResponse:
        """All students as a file for Excel; each download is written down for the heads."""
        made = download.students_file(self.institute, _user(request), language_of(request, "en"))
        return sent_file(made, "text/csv; charset=utf-8", "students.csv")
