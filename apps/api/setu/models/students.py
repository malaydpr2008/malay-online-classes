"""Courses, batches, registrations and students of an institute (slice 025, data-model.md)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Count, F, Q
from django.utils import timezone

from accounts.models import AppendOnlyModel, AppendOnlyQuerySet, User

from .institutes import Institute

UNOPENED_AFTER = timedelta(days=2)


def within(to: str, on_delete: Any, **more: Any) -> Any:
    """A reference inside one institute. PostgreSQL's own key is the pair (institute, id), made in
    the migration, so a row can't point into another institute (research R1)."""
    return models.ForeignKey(to, on_delete=on_delete, db_constraint=False, related_name="+", **more)


def member(on_delete: Any, **more: Any) -> Any:
    return models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=on_delete, related_name="+", **more
    )


def pair(name: str) -> models.UniqueConstraint:
    """What the references of `within` point at."""
    return models.UniqueConstraint(fields=["institute", "id"], name=name)


class Tenant(models.Model):
    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name="+")

    class Meta:
        abstract = True
        default_permissions = ()


# ── Courses and batches ──────────────────────────────────────────────────────────────────────


class CourseQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> CourseQuerySet:
        return self.filter(institute=institute)


class Course(Tenant):
    name = models.CharField(max_length=120)
    about = models.CharField(max_length=500, blank=True)
    subjects = ArrayField(models.CharField(max_length=60), default=list, blank=True)
    in_form = models.BooleanField(default=True)  # can be chosen when registering
    created_at = models.DateTimeField(default=timezone.now)

    objects = CourseQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["name", "pk"]
        constraints = [
            pair("setu_course_pair"),
            models.UniqueConstraint(fields=["institute", "name"], name="setu_course_name_once"),
        ]

    def __str__(self) -> str:
        return self.name


class BatchQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> BatchQuerySet:
        return self.filter(institute=institute)


class Batch(Tenant):
    course = within("setu.Course", models.RESTRICT)
    name = models.CharField(max_length=60)
    days = ArrayField(models.PositiveSmallIntegerField())  # 1 Monday to 7 Sunday
    starts = models.TimeField()
    ends = models.TimeField()
    room = models.CharField(max_length=60, blank=True)
    teacher = within("setu.Person", models.SET_NULL, null=True, blank=True)
    seats = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(500)]
    )
    closed = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    objects = BatchQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["closed", "course__name", "starts", "name", "pk"]
        constraints = [
            pair("setu_batch_pair"),
            models.UniqueConstraint(fields=["course", "name"], name="setu_batch_name_once"),
            models.CheckConstraint(condition=Q(ends__gt=F("starts")), name="setu_batch_times"),
        ]

    def __str__(self) -> str:
        return self.name


class FormChoicesQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> FormChoicesQuerySet:
        return self.filter(institute=institute)


class FormChoices(models.Model):
    """What an institute changed on the registration form (`form.py`). No row: nothing."""

    institute = models.OneToOneField(Institute, on_delete=models.CASCADE, related_name="+")
    hidden = ArrayField(models.CharField(max_length=40), default=list, blank=True)
    questions = models.JSONField(default=list, blank=True)

    objects = FormChoicesQuerySet.as_manager()

    class Meta:
        default_permissions = ()

    def __str__(self) -> str:
        return f"form of {self.institute_id}"


# ── Students ─────────────────────────────────────────────────────────────────────────────────


class Agreement(models.Model):
    """A parent's agreement for a student under 18: which words, who, when (research R11)."""

    agreed_version = models.CharField(max_length=20, blank=True)
    agreed_name = models.CharField(max_length=120, blank=True)
    agreed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True


class StudentQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> StudentQuerySet:
        return self.filter(institute=institute)

    def headcount(self) -> dict[int, int]:
        """Institute → active students: the total the owner may see."""
        rows = self.order_by().filter(status="active").values("institute")
        return {row["institute"]: row["n"] for row in rows.annotate(n=Count("pk"))}


class Student(Tenant, Agreement):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        LEFT = "left", "Left"

    number = models.CharField(max_length=12)
    name = models.CharField(max_length=120)
    born = models.DateField()
    phone = models.CharField(max_length=20)
    details = models.JSONField(default=dict)  # the rest of the form
    course = within("setu.Course", models.RESTRICT)
    batch = within("setu.Batch", models.RESTRICT, null=True, blank=True)
    language = models.CharField(max_length=2, default="hi")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    search = models.TextField()  # name, number and phones, as `students.search_text` writes them
    created_at = models.DateTimeField(default=timezone.now)

    objects = StudentQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["name", "pk"]
        constraints = [
            pair("setu_student_pair"),
            models.UniqueConstraint(fields=["institute", "number"], name="setu_student_number"),
        ]
        indexes = [models.Index(fields=["institute", "status", "name"], name="setu_student_idx")]

    def __str__(self) -> str:
        return f"student {self.number}"


class RegistrationQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> RegistrationQuerySet:
        return self.filter(institute=institute)

    def held_by(self, user: User) -> RegistrationQuerySet:
        """What the person sent themselves, to any institute."""
        return self.filter(sent_by=user).select_related("institute", "course", "student")

    def undecided(self) -> RegistrationQuerySet:
        return self.filter(status__in=Registration.UNDECIDED)

    def declined_before(self, moment: datetime) -> RegistrationQuerySet:
        return self.filter(status=Registration.Status.DECLINED, decided_at__lte=moment)


class Registration(Tenant, Agreement):
    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACT = "contact", "In contact"
        WAITING = "waiting", "Waiting list"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"

    UNDECIDED = (Status.NEW, Status.CONTACT, Status.WAITING)

    sent_by = member(models.SET_NULL, null=True)
    for_self = models.BooleanField()
    # Emptied when it becomes a student, so a child's data exists once (research R4)
    name = models.CharField(max_length=120, blank=True)
    born = models.DateField(null=True)
    phone = models.CharField(max_length=20, blank=True)
    details = models.JSONField(default=dict)
    course = within("setu.Course", models.RESTRICT)
    language = models.CharField(max_length=2, default="hi")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW)
    reason = models.CharField(max_length=500, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    decided_by = member(models.SET_NULL, null=True, blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    student = within("setu.Student", models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    objects = RegistrationQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(status="accepted", student__isnull=False)
                | (~Q(status="accepted") & Q(student__isnull=True)),
                name="setu_accepted_is_a_student",
            )
        ]
        indexes = [models.Index(fields=["institute", "status"], name="setu_registration_idx")]

    def __str__(self) -> str:
        return f"registration {self.pk}"

    @property
    def is_open(self) -> bool:
        return self.status in self.UNDECIDED

    @property
    def is_forgotten(self) -> bool:
        """Nobody opened it for two days: it stands above all others."""
        old = self.created_at <= timezone.now() - UNOPENED_AFTER
        return self.is_open and self.opened_at is None and old


class StudentAccessQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> StudentAccessQuerySet:
        return self.filter(institute=institute)

    def held_by(self, user: User) -> StudentAccessQuerySet:
        """The students this account may see: oneself and one's children."""
        return self.filter(user=user).select_related(
            "institute", "student__course", "student__batch"
        )


class StudentAccess(Tenant):
    class Relation(models.TextChoices):
        SELF = "self", "The student"
        PARENT = "parent", "A parent"

    student = within("setu.Student", models.CASCADE)
    user = member(models.CASCADE)
    relation = models.CharField(max_length=10, choices=Relation.choices)
    created_at = models.DateTimeField(default=timezone.now)

    objects = StudentAccessQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["student", "user"], name="setu_access_once"),
            models.UniqueConstraint(
                fields=["student"], condition=Q(relation="self"), name="setu_access_one_self"
            ),
        ]

    def __str__(self) -> str:
        return f"access {self.pk}"


class JoinCodeQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> JoinCodeQuerySet:
        return self.filter(institute=institute)

    def with_digest(self, digest: str) -> JoinCodeQuerySet:
        """The code itself is the key: whoever has the slip may use it."""
        found = self.filter(digest=digest, expires_at__gt=timezone.now())
        return found.select_related("institute", "student")

    def expired(self, now: datetime) -> JoinCodeQuerySet:
        return self.filter(expires_at__lte=now)


class JoinCode(Tenant):
    """A joining slip (`slips.py`): one at a time per student, gone once used or too old."""

    student = within("setu.Student", models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    made_by = member(models.SET_NULL, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    objects = JoinCodeQuerySet.as_manager()

    class Meta(Tenant.Meta):
        constraints = [models.UniqueConstraint(fields=["student"], name="setu_one_slip")]

    def __str__(self) -> str:
        return f"slip {self.pk}"


class StudentPaperQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> StudentPaperQuerySet:
        return self.filter(institute=institute)


class StudentPaper(Tenant):
    """A student's photo, or a paper they gave. In the database until slice 031 (research R9)."""

    class Kind(models.TextChoices):
        PHOTO = "photo", "Photo of the student"
        PAPER = "paper", "Paper"

    student = within("setu.Student", models.CASCADE)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    name = models.CharField(max_length=80, blank=True)
    content = models.BinaryField()
    type = models.CharField(max_length=20)  # image/jpeg or application/pdf
    created_at = models.DateTimeField(default=timezone.now)

    objects = StudentPaperQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["student"], condition=Q(kind="photo"), name="setu_one_photo"
            )
        ]

    def __str__(self) -> str:
        return f"student paper {self.pk}"


class StudentLogQuerySet(AppendOnlyQuerySet):
    def of(self, institute: Institute) -> StudentLogQuerySet:
        return self.filter(institute=institute)


class StudentLog(AppendOnlyModel):
    """Who looked at a student's record and what they changed, for the heads. Names of fields,
    never values. It goes when the student is deleted (research R10)."""

    class Action(models.TextChoices):
        ADDED = "added", "Added"
        OPENED = "opened", "Looked at"
        CHANGED = "changed", "Changed"
        BATCH = "batch", "Batch changed"
        PAPER_ADDED = "paper_added", "Paper added"
        PAPER_REMOVED = "paper_removed", "Paper removed"
        SLIP = "slip", "Joining slip made"
        LEFT = "left", "Left the institute"
        BACK = "back", "Came back"
        CONNECTED = "connected", "Account connected"
        DISCONNECTED = "disconnected", "Account removed"
        DOCUMENT = "document", "Document made"  # slice 026

    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name="+")
    student = within("setu.Student", models.CASCADE)
    action = models.CharField(max_length=20, choices=Action.choices)
    by = member(models.SET_NULL, null=True)
    detail = models.JSONField(default=dict)
    created_at = models.DateTimeField(default=timezone.now)

    objects = StudentLogQuerySet.as_manager()  # type: ignore[misc]  # the base's, with `of`

    class Meta:
        ordering = ["-created_at", "-pk"]
        default_permissions = ()
        indexes = [models.Index(fields=["student", "-created_at"], name="setu_log_idx")]

    def __str__(self) -> str:
        return f"student log {self.pk}: {self.action}"


class SeriesQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> SeriesQuerySet:
        return self.filter(institute=institute)


class Series(Tenant):
    """The last number given out, per institute, kind and year (research R5)."""

    class Kind(models.TextChoices):
        STUDENT = "student", "Student"
        # slice 026: per financial year, `year` is the year it starts in
        RECEIPT = "receipt", "Receipt"
        ADMISSION = "admission", "Admission letter"
        STUDIES = "studies", '"Studies here" letter'
        CARD = "card", "Identity card"

    kind = models.CharField(max_length=10, choices=Kind.choices)
    year = models.PositiveSmallIntegerField()
    last = models.PositiveIntegerField(default=0)

    objects = SeriesQuerySet.as_manager()

    class Meta(Tenant.Meta):
        constraints = [
            models.UniqueConstraint(fields=["institute", "kind", "year"], name="setu_series_once")
        ]

    def __str__(self) -> str:
        return f"{self.kind} {self.year}: {self.last}"
