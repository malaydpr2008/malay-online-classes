"""What travels in slices 025 and 026: the shapes of requests and answers. No rules here."""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from accounts.models import User, e164_validator
from accounts.phones import normalize

from . import form
from .models import (
    IssuedDocument,
    Kind,
    PagePicture,
    PublicPage,
    Registration,
    Student,
    StudentAccess,
    StudentLog,
    StudentPaper,
)

KINDS = ["text", "long", "date", "phone", "choice", "yes_no"]
OWN_KINDS = ["text", "choice", "yes_no"]
LANGUAGES = User.Language.choices


@extend_schema_field(OpenApiTypes.OBJECT)
class AnswersField(serializers.DictField):
    """Form field → what was typed. `form.read` checks it."""


@extend_schema_field(OpenApiTypes.OBJECT)
class LogDetailField(serializers.JSONField):
    pass


# ── Courses and batches ──────────────────────────────────────────────────────────────────────


class CourseSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=120)
    about = serializers.CharField(max_length=500, allow_blank=True, required=False)
    subjects = serializers.ListField(
        child=serializers.CharField(max_length=60), max_length=15, required=False
    )
    in_form = serializers.BooleanField(required=False)


class TeacherSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class BatchSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    course = serializers.IntegerField()
    course_name = serializers.CharField()
    days = serializers.ListField(child=serializers.IntegerField())
    starts = serializers.TimeField(format="%H:%M")
    ends = serializers.TimeField(format="%H:%M")
    room = serializers.CharField()
    teacher = TeacherSerializer(allow_null=True)
    seats = serializers.IntegerField()
    taken = serializers.IntegerField()
    closed = serializers.BooleanField()


class BatchWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=60)
    course = serializers.IntegerField()
    days = serializers.ListField(
        child=serializers.IntegerField(min_value=1, max_value=7), allow_empty=False, max_length=7
    )
    starts = serializers.TimeField(input_formats=["%H:%M"])
    ends = serializers.TimeField(input_formats=["%H:%M"])
    room = serializers.CharField(max_length=60, allow_blank=True, required=False)
    teacher = serializers.IntegerField(allow_null=True, required=False)
    seats = serializers.IntegerField(min_value=1, max_value=500)
    closed = serializers.BooleanField(required=False)

    def validate_days(self, value: list[int]) -> list[int]:
        return sorted(set(value))


# ── The form ─────────────────────────────────────────────────────────────────────────────────


class WordsSerializer(serializers.Serializer):
    en = serializers.CharField()
    hi = serializers.CharField()


class FormChoiceSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = WordsSerializer()  # type: ignore[assignment]  # shadows Field's (typing only)


class FormItemSerializer(serializers.Serializer):
    key = serializers.CharField()
    label = WordsSerializer()  # type: ignore[assignment]  # shadows Field's (typing only)
    kind = serializers.ChoiceField(choices=KINDS)
    max = serializers.IntegerField()
    required = serializers.BooleanField()  # type: ignore[assignment]  # shadows Field's (typing only)
    choices = FormChoiceSerializer(many=True)


class FormPartSerializer(serializers.Serializer):
    key = serializers.CharField()
    label = WordsSerializer()  # type: ignore[assignment]  # shadows Field's (typing only)
    items = FormItemSerializer(many=True)


class QuestionSerializer(serializers.Serializer):
    key = serializers.CharField(max_length=10, allow_blank=True, required=False)
    en = serializers.CharField(max_length=200)
    hi = serializers.CharField(max_length=200, allow_blank=True, required=False)
    kind = serializers.ChoiceField(choices=OWN_KINDS)
    choices = serializers.ListField(
        child=serializers.CharField(max_length=80), max_length=8, required=False
    )


class FormWriteSerializer(serializers.Serializer):
    hidden = serializers.ListField(child=serializers.CharField(max_length=40), max_length=40)
    questions = serializers.ListField(child=QuestionSerializer(), max_length=form.MAX_QUESTIONS)


class FormSerializer(serializers.Serializer):
    parts = FormPartSerializer(many=True, help_text="The form as people see it")
    agreement = WordsSerializer()
    everything = FormPartSerializer(many=True, help_text="With the hidden fields")
    can_hide = serializers.ListField(child=serializers.CharField())
    hidden = serializers.ListField(child=serializers.CharField())
    questions = QuestionSerializer(many=True)


class FilledSerializer(serializers.Serializer):
    """A filled-in form: from the website, or at the counter."""

    course = serializers.IntegerField()
    answers = AnswersField()
    agreed = serializers.BooleanField(default=False)


# ── Registrations ────────────────────────────────────────────────────────────────────────────


class RegistrationRowSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    course_name = serializers.CharField()
    status = serializers.ChoiceField(choices=Registration.Status.choices)
    forgotten = serializers.BooleanField(help_text="Nobody opened it for two days")
    sent = serializers.DateTimeField()
    student = serializers.IntegerField(allow_null=True)


class RegistrationsSerializer(serializers.Serializer):
    counts = serializers.DictField(child=serializers.IntegerField())
    rows = RegistrationRowSerializer(many=True)


class RegistrationSerializer(RegistrationRowSerializer):
    course = serializers.IntegerField()
    answers = AnswersField()
    age = serializers.IntegerField(allow_null=True)
    for_self = serializers.BooleanField()
    sender = serializers.CharField(allow_null=True)
    agreed_name = serializers.CharField()
    agreed_at = serializers.DateTimeField(allow_null=True)
    reason = serializers.CharField()
    same_child = serializers.ListField(
        child=serializers.CharField(), help_text="Numbers of students who look the same"
    )


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class SeatSerializer(serializers.Serializer):
    course = serializers.IntegerField()
    batch = serializers.IntegerField(allow_null=True, default=None)
    full_ok = serializers.BooleanField(default=False, help_text="Into a full batch, on purpose")


# ── Students ─────────────────────────────────────────────────────────────────────────────────


class AddSerializer(FilledSerializer):
    batch = serializers.IntegerField(allow_null=True, default=None)
    full_ok = serializers.BooleanField(default=False)
    language = serializers.ChoiceField(choices=LANGUAGES, default="hi")


class StudentRowSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    number = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()
    course_name = serializers.CharField()
    batch_name = serializers.CharField(allow_null=True)
    status = serializers.ChoiceField(choices=Student.Status.choices)


class StudentsSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    pages = serializers.IntegerField()
    rows = StudentRowSerializer(many=True)


class AccessSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.CharField()
    relation = serializers.ChoiceField(choices=StudentAccess.Relation.choices)


class StudentPaperSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    kind = serializers.ChoiceField(choices=StudentPaper.Kind.choices)
    name = serializers.CharField()
    type = serializers.CharField()


class StudentPaperFormSerializer(serializers.Serializer):
    """Multipart: JPG, PNG or WebP up to 5 MB; a paper may be a PDF up to 2 MB."""

    kind = serializers.ChoiceField(choices=StudentPaper.Kind.choices)
    name = serializers.CharField(max_length=80, allow_blank=True, default="")
    file = serializers.FileField()


class StudentSerializer(StudentRowSerializer):
    course = serializers.IntegerField()
    batch = serializers.IntegerField(allow_null=True)
    answers = AnswersField()
    age = serializers.IntegerField()
    agreed_name = serializers.CharField()
    agreed_at = serializers.DateTimeField(allow_null=True)
    since = serializers.DateTimeField()
    accounts = AccessSerializer(many=True)
    papers = StudentPaperSerializer(many=True)


class StudentWriteSerializer(serializers.Serializer):
    """The answers, the seat, or whether the student left."""

    answers = AnswersField(required=False)
    agreed = serializers.BooleanField(default=False)
    seat = SeatSerializer(required=False)
    left = serializers.BooleanField(required=False)


class ClassmateSerializer(serializers.Serializer):
    """What a teacher sees of a student. Never a phone or an address (research R13)."""

    number = serializers.CharField()
    name = serializers.CharField()
    photo = serializers.IntegerField(
        allow_null=True, help_text="For `batches/{id}/photos/{photo}/`"
    )


class StudentLogSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=StudentLog.Action.choices)
    by = serializers.CharField(allow_null=True, help_text="Null: a former person")
    detail = LogDetailField()
    at = serializers.DateTimeField()


# ── The member's side ────────────────────────────────────────────────────────────────────────


class OpenCourseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    about = serializers.CharField()
    subjects = serializers.ListField(child=serializers.CharField())


class PageFileSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    width = serializers.IntegerField()
    height = serializers.IntegerField()


class PageFileFormSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=PagePicture.Kind.choices)
    file = serializers.FileField()


class PagePictureSerializer(PageFileSerializer):
    text = serializers.CharField(help_text="What the picture shows")


class PageTeacherSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=80)
    teaches = serializers.CharField(max_length=120, allow_blank=True, default="")


class PagePictureRefSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    text = serializers.CharField(max_length=150)


class PageContentSerializer(serializers.Serializer):
    """What the institute writes. Plain text: no links, no prices, no way to pay (V4)."""

    about = serializers.CharField(max_length=3000, allow_blank=True)
    hours = serializers.CharField(max_length=200, allow_blank=True)
    whatsapp = serializers.CharField(max_length=32, allow_blank=True)
    # DRF hands max_length to the list; the type stubs don't know it
    teachers = PageTeacherSerializer(many=True, max_length=20)  # type: ignore[call-arg]
    teachers_agreed = serializers.BooleanField(help_text="Everybody named here agreed")
    logo = serializers.IntegerField(allow_null=True)
    pictures = PagePictureRefSerializer(many=True, max_length=8)  # type: ignore[call-arg]

    def validate_whatsapp(self, value: str) -> str:
        if not value:
            return ""
        phone = normalize(value)
        e164_validator(phone)
        return phone


class PublicPageSerializer(serializers.Serializer):
    """The page as a visitor sees it."""

    about = serializers.CharField()
    hours = serializers.CharField()
    whatsapp = serializers.CharField()
    address = serializers.CharField()
    phone = serializers.CharField()
    teachers = PageTeacherSerializer(many=True)
    logo = PageFileSerializer(allow_null=True)
    pictures = PagePictureSerializer(many=True)


class PageSerializer(serializers.Serializer):
    state = serializers.ChoiceField(choices=PublicPage.State.choices)
    reason = serializers.CharField()
    public = serializers.BooleanField(help_text="An older or this version is public now")
    content = PageContentSerializer()
    shown = PublicPageSerializer(help_text="`content` as a visitor would see it")


class OpenInstituteSerializer(serializers.Serializer):
    """What anybody reads before they register. No batches, seats or prices (V4, V5)."""

    name = serializers.CharField()
    city = serializers.CharField()
    courses = OpenCourseSerializer(many=True)
    parts = FormPartSerializer(many=True)
    agreement = WordsSerializer()
    page = PublicPageSerializer(allow_null=True, help_text="Null until the owner published one")


class CentreSerializer(serializers.Serializer):
    """Shreeji Tutorials' own centre, for the door on /institute (slice 026c)."""

    slug = serializers.CharField()
    name = serializers.CharField()
    registration_open = serializers.BooleanField(help_text="Its form takes registrations now")


class SendSerializer(FilledSerializer):
    for_self = serializers.BooleanField()
    language = serializers.ChoiceField(choices=LANGUAGES, default="hi")


class SentSerializer(serializers.Serializer):
    id = serializers.IntegerField()


class MyRegistrationSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    institute = serializers.CharField()
    slug = serializers.CharField()
    name = serializers.CharField()
    course_name = serializers.CharField()
    status = serializers.ChoiceField(choices=Registration.Status.choices)
    reason = serializers.CharField()
    sent = serializers.DateTimeField()
    paused = serializers.BooleanField(help_text="The institute can't decide at the moment")


class MyRegistrationFormSerializer(MyRegistrationSerializer):
    course = serializers.IntegerField()
    for_self = serializers.BooleanField()
    agreed = serializers.BooleanField(help_text="A parent agreed before; it isn't asked again")
    answers = AnswersField()


class MyBatchSerializer(serializers.Serializer):
    name = serializers.CharField()
    days = serializers.ListField(child=serializers.IntegerField())
    starts = serializers.TimeField(format="%H:%M")
    ends = serializers.TimeField(format="%H:%M")
    room = serializers.CharField()


class MyMonthSerializer(serializers.Serializer):
    month = serializers.CharField(help_text="YYYY-MM")
    marked = serializers.IntegerField()
    present = serializers.IntegerField()
    absent_days = serializers.ListField(child=serializers.DateField())


class MyDocumentSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    kind = serializers.ChoiceField(choices=Kind.choices)
    number = serializers.CharField()
    date = serializers.DateField()


class MyStudentSerializer(serializers.Serializer):
    """The student's page: for the student and the connected parents (FR-009)."""

    institute = serializers.CharField()
    phone = serializers.CharField(help_text="Of the institute")
    name = serializers.CharField()
    number = serializers.CharField()
    relation = serializers.ChoiceField(choices=StudentAccess.Relation.choices)
    status = serializers.ChoiceField(choices=Student.Status.choices)
    course_name = serializers.CharField()
    batch = MyBatchSerializer(allow_null=True)
    # slice 026
    id = serializers.IntegerField()
    attendance = MyMonthSerializer(many=True)
    documents = MyDocumentSerializer(many=True)


# ── The joining slip ─────────────────────────────────────────────────────────────────────────


class SlipSerializer(serializers.Serializer):
    institute = serializers.CharField()
    name = serializers.CharField(help_text="The student's first name only")


class JoinSerializer(serializers.Serializer):
    relation = serializers.ChoiceField(choices=StudentAccess.Relation.choices)


# ── Documents (slice 026) ────────────────────────────────────────────────────────────────────


class DocumentSettingsSerializer(serializers.Serializer):
    signer_name = serializers.CharField(max_length=80, allow_blank=True)
    signer_title = serializers.CharField(max_length=60, allow_blank=True)
    receipt_note = serializers.CharField(max_length=200, allow_blank=True)
    kinds = serializers.ListField(
        child=serializers.ChoiceField(choices=Kind.choices), max_length=len(Kind.values)
    )


class DocumentRowSerializer(serializers.Serializer):
    """One line of the list. Never an amount: nothing to add up (FR-005)."""

    id = serializers.IntegerField()
    kind = serializers.ChoiceField(choices=Kind.choices)
    number = serializers.CharField()
    date = serializers.DateField()
    name = serializers.CharField(help_text="Received from, or the student")
    student = serializers.IntegerField(allow_null=True)
    cancelled = serializers.BooleanField()


class DocumentsSerializer(serializers.Serializer):
    pages = serializers.IntegerField()
    rows = DocumentRowSerializer(many=True)


class DocumentSerializer(DocumentRowSerializer):
    language = serializers.ChoiceField(choices=LANGUAGES)
    code = serializers.CharField(help_text="As printed, for the check")
    values = serializers.DictField(help_text="What the paper prints, fixed when it was made")
    made_by = serializers.CharField(allow_null=True)
    made_at = serializers.DateTimeField()
    cancelled_at = serializers.DateTimeField(allow_null=True)
    cancelled_by = serializers.CharField(allow_null=True)
    reason = serializers.CharField()


class ReceiptWriteSerializer(serializers.Serializer):
    student = serializers.IntegerField(allow_null=True, default=None)
    received_from = serializers.CharField(max_length=120)
    purpose = serializers.CharField(max_length=200)
    rupees = serializers.IntegerField(min_value=1, max_value=10_00_000)
    way = serializers.ChoiceField(choices=IssuedDocument.Way.choices)
    reference = serializers.CharField(max_length=40, allow_blank=True, default="")
    date = serializers.DateField(required=False)
    language = serializers.ChoiceField(choices=LANGUAGES)


class MadeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    number = serializers.CharField()


class LetterWriteSerializer(serializers.Serializer):
    """For an admission letter, a "studies here" letter or one identity card (slice 026 US4)."""

    language = serializers.ChoiceField(choices=LANGUAGES, required=False)
    purpose = serializers.CharField(max_length=160, allow_blank=True, default="")
    start = serializers.DateField(required=False, help_text="Admission: from (default: joined)")
    valid_until = serializers.DateField(required=False, help_text="Card (default: 31 March)")


class CardsWriteSerializer(serializers.Serializer):
    language = serializers.ChoiceField(choices=LANGUAGES)
    valid_until = serializers.DateField(required=False, help_text="Default: 31 March")


class CancelSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=200)


# ── Attendance (slice 026 delivery B) ────────────────────────────────────────────────────────


class TodayBatchSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    course_name = serializers.CharField()
    starts = serializers.TimeField(format="%H:%M")
    ends = serializers.TimeField(format="%H:%M")
    room = serializers.CharField()


class TodayRowSerializer(serializers.Serializer):
    batch = TodayBatchSerializer()
    students = serializers.IntegerField()
    marked = serializers.BooleanField()
    absent = serializers.IntegerField()


class TodaySerializer(serializers.Serializer):
    date = serializers.DateField()
    rows = TodayRowSerializer(many=True)


class DayLineSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    number = serializers.CharField()
    name = serializers.CharField()
    photo = serializers.IntegerField(allow_null=True)
    present = serializers.BooleanField(allow_null=True, help_text="Null: not marked that day")


class DaySerializer(serializers.Serializer):
    batch = TodayBatchSerializer()
    date = serializers.DateField()
    students = DayLineSerializer(many=True)
    saved_by = serializers.CharField(allow_null=True)
    saved_at = serializers.DateTimeField(allow_null=True)
    closed = serializers.BooleanField(help_text="This person may no longer change the day")


class DayWriteSerializer(serializers.Serializer):
    absent = serializers.ListField(child=serializers.IntegerField(), max_length=500)


class DayLogSerializer(serializers.Serializer):
    by = serializers.CharField(allow_null=True)
    at = serializers.DateTimeField()
    absent = serializers.IntegerField()
    changed = serializers.ListField(child=serializers.CharField())
