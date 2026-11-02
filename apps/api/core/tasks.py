from celery import shared_task
from django.core.cache import cache
from django.utils import timezone

HEARTBEAT_KEY = "worker:last_heartbeat"


@shared_task(name="core.heartbeat", ignore_result=True)
def heartbeat() -> None:
    """Scheduled by beat every 60 s: a cheap signal that the worker is alive."""
    cache.set(HEARTBEAT_KEY, timezone.now().isoformat(), timeout=300)
