"""Papers an institute gives out, and attendance (slice 026, see its data-model.md).

A document is made once and never changed: what it prints is copied into `values` when it is made.
A head can cancel it with a reason; its number stays used.
"""

from __future__ import annotations

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q
from django.utils import timezone

from accounts.models import AppendOnlyModel, AppendOnlyQuerySet

from .institutes import Institute
from .students import Tenant, member, within


class Kind(models.TextChoices):
    RECEIPT = "receipt", "Receipt"
    ADMISSION = "admission", "Admission letter"
    STUDIES = "studies", '"Studies here" letter'
    CARD = "card", "Identity card"


class DocumentSettingsQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> DocumentSettingsQuerySet:
        return self.filter(institute=institute)


class DocumentSettings(models.Model):
    """What every paper of an institute says about who signs it. Changed by a head."""

    institute = models.OneToOneField(Institute, on_delete=models.CASCADE, related_name="+")
    signer_name = models.CharField(max_length=80, blank=True)
    signer_title = models.CharField(max_length=60, blank=True)
    receipt_note = models.CharField(max_length=200, blank=True)
    kinds = ArrayField(models.CharField(max_length=10, choices=Kind.choices), default=list)
    changed_by = member(models.SET_NULL, null=True, blank=True)
    changed_at = models.DateTimeField(null=True, blank=True)

    objects = DocumentSettingsQuerySet.as_manager()

    class Meta:
        default_permissions = ()

    def __str__(self) -> str:
        return f"document settings {self.pk}"


class IssuedDocumentQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> IssuedDocumentQuerySet:
        return self.filter(institute=institute)

    def with_code(self, code: str) -> IssuedDocumentQuerySet:
        """The public check (research R3): anybody holding the paper may read five facts."""
        return self.filter(code=code).select_related("institute")


class IssuedDocument(Tenant):
    class Way(models.TextChoices):
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        CHEQUE = "cheque", "Cheque"
        BANK = "bank", "Bank transfer"
        OTHER = "other", "Other"

    kind = models.CharField(max_length=10, choices=Kind.choices)
    number = models.CharField(max_length=20)
    fy = models.PositiveSmallIntegerField()  # 2027 for 2027-28
    code = models.CharField(max_length=10, unique=True)
    language = models.CharField(max_length=2)
    student = within("setu.Student", models.SET_NULL, null=True, blank=True)
    values = models.JSONField()
    search = models.TextField()  # name and number, small letters
    made_by = member(models.SET_NULL, null=True)
    made_at = models.DateTimeField(default=timezone.now)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = member(models.SET_NULL, null=True, blank=True)
    reason = models.CharField(max_length=200, blank=True)

    objects = IssuedDocumentQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["-made_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["institute", "kind", "number"], name="setu_document_number"
            ),
            # One valid identity card per student (research R7)
            models.UniqueConstraint(
                fields=["institute", "student"],
                condition=Q(kind="card", cancelled_at__isnull=True),
                name="setu_one_live_card",
            ),
        ]
        indexes = [models.Index(fields=["institute", "kind", "-made_at"], name="setu_document_idx")]

    def __str__(self) -> str:
        return f"{self.kind} {self.number}"

    @property
    def cancelled(self) -> bool:
        return self.cancelled_at is not None


# ── Attendance (slice 026 delivery B, research R5) ───────────────────────────────────────────


class ClassDayQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> ClassDayQuerySet:
        return self.filter(institute=institute)


class ClassDay(Tenant):
    """One batch on one day, once its attendance was saved."""

    batch = within("setu.Batch", models.CASCADE)
    day = models.DateField()
    saved_by = member(models.SET_NULL, null=True)
    saved_at = models.DateTimeField(default=timezone.now)

    objects = ClassDayQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["-day", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["institute", "id"], name="setu_classday_pair"),
            models.UniqueConstraint(fields=["batch", "day"], name="setu_classday_once"),
        ]

    def __str__(self) -> str:
        return f"class day {self.pk}"


class MarkQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> MarkQuerySet:
        return self.filter(institute=institute)


class Mark(Tenant):
    class_day = within("setu.ClassDay", models.CASCADE)
    student = within("setu.Student", models.CASCADE)
    present = models.BooleanField()

    objects = MarkQuerySet.as_manager()

    class Meta(Tenant.Meta):
        constraints = [
            models.UniqueConstraint(fields=["class_day", "student"], name="setu_mark_once")
        ]
        indexes = [models.Index(fields=["student", "class_day"], name="setu_mark_student_idx")]

    def __str__(self) -> str:
        return f"mark {self.pk}"


class ClassDayLogQuerySet(AppendOnlyQuerySet):
    def of(self, institute: Institute) -> ClassDayLogQuerySet:
        return self.filter(institute=institute)


class ClassDayLog(AppendOnlyModel):
    """Every save of a day: who, when, how many absent, and whose mark changed."""

    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name="+")
    class_day = within("setu.ClassDay", models.CASCADE)
    by = member(models.SET_NULL, null=True)
    absent = models.PositiveSmallIntegerField()
    changed = ArrayField(models.CharField(max_length=12), default=list)  # student numbers
    created_at = models.DateTimeField(default=timezone.now)

    objects = ClassDayLogQuerySet.as_manager()  # type: ignore[misc]  # the base's, with `of`

    class Meta:
        ordering = ["-created_at", "-pk"]
        default_permissions = ()

    def __str__(self) -> str:
        return f"class day log {self.pk}"
