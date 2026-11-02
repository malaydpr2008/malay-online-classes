from __future__ import annotations

import logging

import requests
from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)


class WebUnavailable(Exception):
    pass


@shared_task(
    name="cms.revalidate_web",
    autoretry_for=(WebUnavailable,),
    retry_backoff=2,
    retry_jitter=False,
    max_retries=3,
)
def revalidate_web() -> int:
    """POST the internal web route that expires the `cms` cache tag (contracts/revalidation.md)."""
    try:
        response = requests.post(
            settings.WEB_REVALIDATE_URL,
            json={"tags": ["cms"]},
            headers={"X-Revalidate-Secret": settings.CMS_REVALIDATE_SECRET},
            timeout=5,
        )
    except requests.RequestException as exc:
        raise WebUnavailable(str(exc)) from exc
    if response.status_code >= 500:
        raise WebUnavailable(f"web answered {response.status_code}")
    if response.status_code != 200:
        logger.error(
            "cms: the website refused the revalidation call (%s); check CMS_REVALIDATE_SECRET",
            response.status_code,
        )
    return response.status_code
