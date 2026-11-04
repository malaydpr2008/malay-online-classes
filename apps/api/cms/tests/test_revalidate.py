"""FR-017 / FR-018 / contracts/revalidation.md: publish → one authenticated call to the website."""

import pytest
import responses
from django.core.cache import cache
from wagtail.models import Locale

from cms.models import Footer
from cms.tasks import WebUnavailable, revalidate_web

from .factories import build_site, hero

pytestmark = pytest.mark.django_db
WEB = "http://web.test/cms-revalidate"


@pytest.fixture(autouse=True)
def _commit(monkeypatch):
    # tests run inside a transaction: fire on_commit callbacks at once (Celery is eager in tests)
    monkeypatch.setattr("cms.revalidate.transaction.on_commit", lambda callback: callback())


@pytest.fixture(autouse=True)
def _web(settings):
    settings.CMS_REVALIDATE_SECRET = "s" * 40
    settings.WEB_REVALIDATE_URL = WEB
    cache.clear()
    with responses.RequestsMock(assert_all_requests_are_fired=False) as mock:
        mock.add(responses.POST, WEB, json={"revalidated": True})
        yield mock


def test_publishing_calls_the_website_with_the_secret(_web):
    home = build_site()["home"]
    _web.calls.reset()
    cache.clear()
    home.body = [hero("New headline")]
    home.save_revision().publish()
    assert len(_web.calls) == 1
    call = _web.calls[0]
    assert call.request.headers["X-Revalidate-Secret"] == "s" * 40
    assert call.request.body == b'{"tags": ["cms"]}'


def test_a_burst_of_changes_is_coalesced(_web, monkeypatch):
    # longer than build_site() takes on a busy machine: this tests the rule, not the clock
    monkeypatch.setattr("cms.revalidate.COALESCE_SECONDS", 120)
    build_site()  # many publishes in a row
    assert len(_web.calls) == 1


def test_snippet_save_and_page_unpublish_signal(_web):
    site = build_site()
    cache.clear()
    _web.calls.reset()
    Footer.objects.create(locale=Locale.objects.get(language_code="en"), about="x")
    assert len(_web.calls) == 1
    cache.clear()
    site["about"].unpublish()
    assert len(_web.calls) == 2


def test_without_a_secret_nothing_is_sent(_web, settings):
    settings.CMS_REVALIDATE_SECRET = ""
    build_site()
    assert len(_web.calls) == 0


def test_server_errors_are_retried(_web):
    _web.replace(responses.POST, WEB, status=502)
    with pytest.raises(WebUnavailable):
        revalidate_web.run()


def test_a_refusal_is_not_retried(_web):
    _web.replace(responses.POST, WEB, status=401)
    assert revalidate_web.run() == 401
