from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base for every domain model: creation and last-update timestamps (UTC)."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
