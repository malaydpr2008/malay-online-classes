import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from .factories import answers_site, learner


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()  # throttles and the like threshold
    yield
    cache.clear()


@pytest.fixture
def pages(db):
    return answers_site()


@pytest.fixture
def anon():
    return APIClient()


@pytest.fixture
def user(db):
    return learner()


@pytest.fixture
def api(user):
    client = APIClient()
    client.force_authenticate(user)
    return client
