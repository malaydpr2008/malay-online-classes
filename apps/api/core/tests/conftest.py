"""Fixtures for the two-way language rule (slice 018d): one-language content of every kind."""

from __future__ import annotations

from typing import Any

import pytest
from django.core.cache import cache

from . import language_fixtures as build


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def hindi_only_page(db: Any) -> Any:
    return build.hindi_only_page()


@pytest.fixture
def english_only_page(db: Any) -> Any:
    return build.english_only_page()


@pytest.fixture
def hindi_only_course(db: Any) -> Any:
    return build.hindi_only_course()


@pytest.fixture
def english_only_course(db: Any) -> Any:
    return build.english_only_course()


@pytest.fixture
def mixed_course(db: Any) -> Any:
    return build.mixed_course()


@pytest.fixture
def hindi_only_question(db: Any) -> Any:
    return build.hindi_only_question()


@pytest.fixture
def english_only_question(db: Any) -> Any:
    return build.english_only_question()
