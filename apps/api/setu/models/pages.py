"""The public page of an institute (slice 025 US5): what is public, and what waits for the check."""

from __future__ import annotations

from typing import Any

from django.db import models
from django.utils import timezone

from .institutes import Institute
from .students import Tenant, member


class PublicPageQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> PublicPageQuerySet:
        return self.filter(institute=institute)

    def waiting(self) -> PublicPageQuerySet:
        """For the owner, who checks every page. Of a paused institute nothing waits."""
        rows = self.filter(state="waiting", institute__status=Institute.Status.APPROVED)
        return rows.select_related("institute").order_by("sent_at", "pk")


class PublicPage(models.Model):
    """`draft` is what its people write; `live` is the copy the owner has seen."""

    class State(models.TextChoices):
        DRAFT = "draft", "Not sent"
        WAITING = "waiting", "Waiting for the check"
        LIVE = "live", "Public"
        RETURNED = "returned", "Sent back"

    institute = models.OneToOneField(Institute, on_delete=models.CASCADE, related_name="+")
    state = models.CharField(max_length=10, choices=State.choices, default=State.DRAFT)
    draft = models.JSONField(default=dict)
    live = models.JSONField(null=True, blank=True)
    # grows with every change: the owner publishes what was on the screen, or nothing
    version = models.PositiveIntegerField(default=0)
    reason = models.CharField(max_length=500, blank=True)  # why sent back
    sent_at = models.DateTimeField(null=True, blank=True)
    checked_by = member(models.SET_NULL, null=True, blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)

    objects = PublicPageQuerySet.as_manager()

    class Meta:
        default_permissions = ()

    def __str__(self) -> str:
        return f"page {self.pk}"


class PagePictureQuerySet(models.QuerySet):
    def of(self, institute: Institute) -> PagePictureQuerySet:
        return self.filter(institute=institute)


class PagePicture(Tenant):
    """Drawn again without hidden data. Public only while the live page shows it."""

    class Kind(models.TextChoices):
        LOGO = "logo", "Logo"
        PICTURE = "picture", "Picture"

    kind = models.CharField(max_length=10, choices=Kind.choices)
    content = models.BinaryField()
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    created_at = models.DateTimeField(default=timezone.now)

    objects = PagePictureQuerySet.as_manager()

    class Meta(Tenant.Meta):
        ordering = ["pk"]

    def __str__(self) -> str:
        return f"page picture {self.pk}"

    def size(self) -> dict[str, Any]:
        return {"id": self.pk, "width": self.width, "height": self.height}
