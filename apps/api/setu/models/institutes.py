"""The institute service of Shreeji Tutorials, formerly Vidya Setu (specs/024-vidya-setu/data-
model.md).

Rows that belong to one institute are read with `.objects.of(institute)`. The few other ways in
are the named methods below; `tests/test_source.py` refuses anything else (research R1).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Count, Q
from django.utils import timezone
from wagtail.contrib.settings.models import BaseGenericSetting

from accounts.models import AppendOnlyModel, AppendOnlyQuerySet, User, e164_validator
from core.models import TimeStampedModel

RUN_SETU = "setu.run_setu"


class Role(models.TextChoices):
    HEAD = "head", "Head"
    FRONT_DESK = "front_desk", "Front desk"
    PAGE_MANAGER = "page_manager", "Page manager"
    TEACHER = "teacher", "Teacher"


def in_order(roles: Any) -> list[str]:
    """Each role once, in the order above, whatever order they were ticked in."""
    return [role for role in Role.values if role in set(roles)]


class SetuSettings(BaseGenericSetting):
    """Edited only on the owner's page (`workspace_views.py`)."""

    open_to_members = models.BooleanField(
        "Open to every member",
        default=False,
        help_text="Off: only our own staff can open an institute.",
    )

    class Meta:
        verbose_name = "Shreeji Tutorials settings"
        default_permissions = ()

    def __str__(self) -> str:
        return "Shreeji Tutorials settings"


class Institute(TimeStampedModel):
    class Kind(models.TextChoices):
        COACHING = "coaching", "Coaching institute"
        SCHOOL = "school", "School"
        COLLEGE = "college", "College"

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting for you"
        APPROVED = "approved", "Open"
        DECLINED = "declined", "Declined"
        PAUSED = "paused", "Paused"

    slug = models.SlugField(max_length=60, unique=True)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    name = models.CharField(max_length=120)
    city = models.CharField(max_length=80)
    address = models.CharField(max_length=300)
    phone = models.CharField(max_length=20, validators=[e164_validator])
    teaches = models.CharField(max_length=500)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WAITING)
    reason = models.CharField(max_length=500, blank=True)  # why declined or paused
    applied_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    applied_at = models.DateTimeField(default=timezone.now)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    # Shreeji Tutorials' own centre: its public page is the brand page /institute (slice 026c
    # FR-018)
    brand_centre = models.BooleanField(default=False)

    class Meta:
        ordering = ["name", "pk"]
        default_permissions = ()
        # No role has it, so only Super Admins do (research R9)
        permissions = [("run_setu", "Can approve institutes and pause them")]
        constraints = [
            models.UniqueConstraint(
                fields=["applied_by"],
                condition=Q(status="waiting"),
                name="setu_one_waiting_application",
            ),
            models.UniqueConstraint(
                fields=["brand_centre"],
                condition=Q(brand_centre=True),
                name="setu_one_brand_centre",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    @property
    def is_open(self) -> bool:
        """Its people may change things."""
        return self.status == self.Status.APPROVED

    @property
    def was_approved(self) -> bool:
        """It has people and records."""
        return self.status in (self.Status.APPROVED, self.Status.PAUSED)


# ── Rows of one institute ────────────────────────────────────────────────────────────────────


class PaperQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> PaperQuerySet:
        return self.filter(institute=institute)

    def decided_before(self, moment: datetime) -> PaperQuerySet:
        return self.filter(institute__decided_at__lte=moment)


class Paper(models.Model):
    """What shows that the institute is real. For the owner only, in the database (research R6)."""

    class Kind(models.TextChoices):
        PHOTO = "image/jpeg", "Photo"
        PDF = "application/pdf", "PDF"

    institute = models.OneToOneField(Institute, on_delete=models.CASCADE, related_name="+")
    content = models.BinaryField()
    kind = models.CharField(max_length=20, choices=Kind.choices)
    created_at = models.DateTimeField(default=timezone.now)

    objects = PaperQuerySet.as_manager()

    class Meta:
        default_permissions = ()

    def __str__(self) -> str:
        return f"paper {self.pk}"


class PersonQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> PersonQuerySet:
        return self.filter(institute=institute)

    def held_by(self, user: User) -> PersonQuerySet:
        """The person's own places, in any institute."""
        return self.filter(user=user).select_related("institute")

    def headcount(self) -> dict[int, tuple[int, int]]:
        """Institute → (people, heads who can still sign in): the totals the owner may see."""
        heads = Count("pk", filter=Q(roles__contains=[Role.HEAD.value], user__is_active=True))
        rows = self.order_by().values("institute").annotate(people=Count("pk"), heads=heads)
        return {row["institute"]: (row["people"], row["heads"]) for row in rows}


class Person(models.Model):
    """Somebody's place in an institute. Not a role of our website: never `is_staff` (R2)."""

    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    roles = ArrayField(models.CharField(max_length=20, choices=Role.choices))
    created_at = models.DateTimeField(default=timezone.now)

    objects = PersonQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "pk"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(fields=["institute", "user"], name="setu_person_once"),
            # what a batch's teacher points at (slice 025, `students.within`)
            models.UniqueConstraint(fields=["institute", "id"], name="setu_person_pair"),
            models.CheckConstraint(condition=Q(roles__len__gt=0), name="setu_person_has_a_role"),
        ]

    def __str__(self) -> str:
        return f"person {self.pk}"

    @property
    def is_head(self) -> bool:
        return Role.HEAD in self.roles


class InviteQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> InviteQuerySet:
        return self.filter(institute=institute)

    def usable(self) -> InviteQuerySet:
        return self.filter(expires_at__gt=timezone.now())

    def with_digest(self, digest: str) -> InviteQuerySet:
        """The link itself is the key: whoever has it may look at it and use it."""
        return self.usable().filter(digest=digest).select_related("institute")

    def expired(self, now: datetime) -> InviteQuerySet:
        return self.filter(expires_at__lte=now)


class Invite(models.Model):
    """A one-time link into an institute (research R7). Gone once used, taken back or expired."""

    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name="+")
    name = models.CharField(max_length=80)  # so the head knows whose link it is
    roles = ArrayField(models.CharField(max_length=20, choices=Role.choices))
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    made_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(default=timezone.now)

    objects = InviteQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "pk"]
        default_permissions = ()

    def __str__(self) -> str:
        return f"invite {self.pk}"


class RecordQuerySet(AppendOnlyQuerySet):
    def of(self, institute: Institute) -> RecordQuerySet:
        return self.filter(institute=institute)


class Record(AppendOnlyModel):
    """What happened in an institute, for its heads (FR-012). Never a phone, address or email."""

    class Action(models.TextChoices):
        APPLIED = "applied", "Applied"
        CORRECTED = "corrected", "Corrected the application"
        APPROVED = "approved", "Approved"
        DECLINED = "declined", "Declined"
        PAUSED = "paused", "Paused"
        RESUMED = "resumed", "Opened again"
        RENAMED = "renamed", "Name changed"
        HEAD_LINK = "head_link", "Link for a new head made"
        INVITED = "invited", "Invitation made"
        INVITE_WITHDRAWN = "invite_withdrawn", "Invitation taken back"
        JOINED = "joined", "Joined"
        ROLES_CHANGED = "roles_changed", "Roles changed"
        REMOVED = "removed", "Removed"
        LEFT = "left", "Left"
        DETAILS_CHANGED = "details_changed", "Details changed"
        # slice 025
        COURSE_SAVED = "course_saved", "Course changed"
        COURSE_DELETED = "course_deleted", "Course deleted"
        BATCH_SAVED = "batch_saved", "Batch changed"
        BATCH_DELETED = "batch_deleted", "Batch deleted"
        FORM_CHANGED = "form_changed", "Registration form changed"
        STUDENT_DELETED = "student_deleted", "Student deleted"
        STUDENTS_DOWNLOADED = "students_downloaded", "Student list downloaded"
        PAGE_SENT = "page_sent", "Public page sent for the check"
        PAGE_PUBLISHED = "page_published", "Public page published"
        PAGE_RETURNED = "page_returned", "Public page sent back"
        # slice 026
        DOCUMENT_MADE = "document_made", "Document made"
        DOCUMENT_CANCELLED = "document_cancelled", "Document cancelled"
        DOCUMENTS_SET = "documents_set", "Document settings changed"
        RECEIPTS_DOWNLOADED = "receipts_downloaded", "Receipt list downloaded"
        ATTENDANCE_DOWNLOADED = "attendance_downloaded", "Attendance downloaded"
        # slice 026c
        BRAND_CENTRE_SET = "brand_centre_set", "Marked as Shreeji Tutorials' own centre"
        BRAND_CENTRE_CLEARED = "brand_centre_cleared", "No longer Shreeji Tutorials' own centre"

    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name="+")
    action = models.CharField(max_length=30, choices=Action.choices)
    # Null: a former person (their website account is gone)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    subject = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    detail = models.JSONField(default=dict)
    created_at = models.DateTimeField(default=timezone.now)

    objects = RecordQuerySet.as_manager()  # type: ignore[misc]  # the base's, with `of`

    class Meta:
        ordering = ["-created_at", "-pk"]
        default_permissions = ()
        indexes = [models.Index(fields=["institute", "-created_at"], name="setu_record_idx")]

    def __str__(self) -> str:
        return f"record {self.pk}: {self.action}"


# ── The second step of a head ────────────────────────────────────────────────────────────────


class StepCode(models.Model):
    """The code our bot sent, kept only as a hash (research R3)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    digest = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    tries = models.PositiveSmallIntegerField(default=0)

    class Meta:
        default_permissions = ()

    def __str__(self) -> str:
        return f"step code {self.pk}"
