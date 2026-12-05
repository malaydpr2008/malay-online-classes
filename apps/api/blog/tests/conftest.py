import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from .factories import blog_site


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()  # throttles and the like threshold
    yield
    cache.clear()


@pytest.fixture
def pages(db):
    return blog_site()


@pytest.fixture
def anon():
    return APIClient()
