from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from .models import Institute, Invite, JoinCode, Paper, Registration, StepCode

KEEP = timedelta(days=90)  # papers after the decision, and declined applications (FR-007)


@shared_task(name="setu.purge", ignore_result=True)
def purge() -> int:
    now = timezone.now()
    declined = Institute.objects.filter(status=Institute.Status.DECLINED)
    gone = [
        declined.filter(decided_at__lte=now - KEEP).delete(),
        Paper.objects.decided_before(now - KEEP).delete(),
        Invite.objects.expired(now).delete(),
        JoinCode.objects.expired(now).delete(),
        Registration.objects.declined_before(now - KEEP).delete(),
        StepCode.objects.filter(expires_at__lte=now).delete(),
    ]
    return sum(number for number, _ in gone)
