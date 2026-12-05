"""Scheduled go-live (T027): the beat task publishes due articles through Wagtail's own command."""

from datetime import timedelta

import pytest
from django.conf import settings
from django.utils import timezone
from wagtail.models import Revision

from blog.models import ArticlePage
from blog.tests.factories import article
from cms.tasks import publish_scheduled

pytestmark = pytest.mark.django_db


def test_due_articles_go_live_and_later_ones_wait(pages):
    soon = article("Soon", "soon-one", go_live_at=timezone.now() + timedelta(minutes=5))
    later = article("Later", "later-one", go_live_at=timezone.now() + timedelta(days=2))
    assert not soon.live and not later.live
    # the time comes: move `soon`'s go-live (approved and in the revision's content) into the past
    past = timezone.now() - timedelta(minutes=1)
    revision = Revision.objects.get(object_id=str(soon.pk), approved_go_live_at__isnull=False)
    revision.approved_go_live_at = past
    revision.content["go_live_at"] = past.isoformat()
    revision.save()
    publish_scheduled()
    soon, later = ArticlePage.objects.get(pk=soon.pk), ArticlePage.objects.get(pk=later.pk)
    assert soon.live and soon.published_at is not None  # page_published fired
    assert not later.live


def test_the_task_runs_every_minute():
    entry = settings.CELERY_BEAT_SCHEDULE["cms-publish-scheduled"]
    assert entry == {"task": "cms.publish_scheduled", "schedule": 60.0}
