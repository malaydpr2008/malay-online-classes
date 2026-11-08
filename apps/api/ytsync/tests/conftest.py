import pytest
from django.core.cache import cache

from accounts.roles import CONTENT_EDITOR
from courses.models import ChapterPage
from courses.tests.factories import course, site

from .factories import Generated, staff


@pytest.fixture(autouse=True)
def _clean(settings):
    settings.YOUTUBE_FIXTURES = True
    settings.YOUTUBE_API_KEY = ""
    settings.VIDEO_FETCH_YOUTUBE_POSTERS = False
    settings.CMS_REVALIDATE_SECRET = ""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def pages(db):
    return site()


@pytest.fixture
def series(pages):
    """A published series course with one empty chapter and one with an article lesson."""
    page = course("Physics on YouTube", "physics-on-youtube", chapters=2, lessons=0,
                  resource_lesson=False, format="series")  # fmt: skip
    return page


@pytest.fixture
def chapter(series):
    return ChapterPage.objects.child_of(series).order_by("path").first()


@pytest.fixture
def editor(db):
    return staff(CONTENT_EDITOR)


@pytest.fixture
def big_playlist():
    return Generated(count=200)
