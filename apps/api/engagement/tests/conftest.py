import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()  # throttles, the threshold and the public-lesson cache
    yield
    cache.clear()


@pytest.fixture
def learner(db):
    return get_user_model().objects.create_user(
        email="learner@example.com", password="x-Pass-12345", full_name="Priya Sharma"
    )


@pytest.fixture
def other(db):
    return get_user_model().objects.create_user(
        email="other@example.com", password="x-Pass-12345", full_name="Ravi Kumar"
    )


@pytest.fixture
def anon():
    return APIClient()


@pytest.fixture
def api(learner):
    client = APIClient()
    client.force_authenticate(learner)
    return client


@pytest.fixture
def api_other(other):
    client = APIClient()
    client.force_authenticate(other)
    return client
