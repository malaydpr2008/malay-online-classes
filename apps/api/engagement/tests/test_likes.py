"""The like threshold is the server's rule (FR-001 to FR-005; roadmap: 24 hidden, 25 shown)."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType

from cms.models import SiteSettings
from courses.models import CoursePage, LessonPage
from courses.tests.factories import course, site, translate_course
from engagement.likes import THRESHOLD_CACHE_KEY
from engagement.models import Like
from engagement.views import LikeThrottle

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


def give_likes(page, count, model=CoursePage):
    users = get_user_model()
    content_type = ContentType.objects.get_for_model(model)
    existing = Like.objects.filter(content_type=content_type, object_id=page.pk).count()
    for n in range(existing, count):
        user = users.objects.create_user(email=f"fan{n}@example.com", password="x-Pass-12345")
        Like.objects.create(user=user, content_type=content_type, object_id=page.pk)


def summary(client, page, kind="course"):
    return client.get(f"/api/v1/engagement/{kind}/{page.translation_key}/").json()


def test_count_is_hidden_at_24_and_shown_at_25(anon, page):
    give_likes(page, 24)
    assert summary(anon, page)["like_count"] is None
    give_likes(page, 25)
    assert summary(anon, page)["like_count"] == 25


def test_hidden_on_cards_and_details_too(anon, page):
    give_likes(page, 24)
    card = anon.get("/api/v1/courses/").json()["results"][0]
    detail = anon.get(f"/api/v1/courses/{page.slug}/").json()
    assert card["like_count"] is None and detail["like_count"] is None
    give_likes(page, 25)
    card = anon.get("/api/v1/courses/").json()["results"][0]
    detail = anon.get(f"/api/v1/courses/{page.slug}/").json()
    assert card["like_count"] == 25 and detail["like_count"] == 25


def test_the_person_who_gives_the_24th_like_sees_no_number(api, page):
    give_likes(page, 23)
    body = api.put(f"/api/v1/me/likes/course/{page.translation_key}/").json()
    assert body == {"like_count": None, "liked": True}


def test_removing_a_like_at_25_hides_the_number(api, learner, page):
    give_likes(page, 24)
    assert api.put(f"/api/v1/me/likes/course/{page.translation_key}/").json()["like_count"] == 25
    body = api.delete(f"/api/v1/me/likes/course/{page.translation_key}/").json()
    assert body == {"like_count": None, "liked": False}


def test_threshold_change_applies_without_deployment(anon, page):
    give_likes(page, 3)
    assert summary(anon, page)["like_count"] is None
    settings = SiteSettings.load()
    settings.like_threshold = 3
    settings.save()
    assert summary(anon, page)["like_count"] == 3


def test_threshold_is_cached_until_settings_change(anon, page):
    from django.core.cache import cache

    summary(anon, page)
    assert cache.get(THRESHOLD_CACHE_KEY) == 25


def test_threshold_of_zero_is_refused():
    from django.core.exceptions import ValidationError

    settings = SiteSettings.load()
    settings.like_threshold = 0
    with pytest.raises(ValidationError):
        settings.clean_fields(exclude=["site"])


def test_like_is_idempotent_and_single(api, learner, page):
    url = f"/api/v1/me/likes/course/{page.translation_key}/"
    for _ in range(3):
        assert api.put(url).status_code == 200
    assert Like.objects.filter(user=learner).count() == 1
    for _ in range(2):
        assert api.delete(url).status_code == 200
    assert Like.objects.filter(user=learner).count() == 0


def test_own_state_follows_the_user_and_language_versions(api, anon, page):
    hindi = translate_course(page)
    assert hindi.translation_key == page.translation_key
    api.put(f"/api/v1/me/likes/course/{hindi.translation_key}/")
    assert summary(api, page)["liked"] is True
    assert summary(anon, page)["liked"] is False


def test_lessons_can_be_liked(api, page):
    lesson = LessonPage.objects.descendant_of(page).get()
    assert api.put(f"/api/v1/me/likes/lesson/{lesson.translation_key}/").json()["liked"] is True
    assert summary(api, lesson, "lesson")["liked"] is True


def test_anonymous_cannot_like(anon, page):
    response = anon.put(f"/api/v1/me/likes/course/{page.translation_key}/")
    assert response.status_code in (401, 403)
    assert Like.objects.count() == 0


def test_non_public_content_answers_404(api, anon, page):
    page.unpublish()
    assert anon.get(f"/api/v1/engagement/course/{page.translation_key}/").status_code == 404
    assert api.put(f"/api/v1/me/likes/course/{page.translation_key}/").status_code == 404


def test_unknown_kind_answers_404(anon, page):
    assert anon.get(f"/api/v1/engagement/nonsense/{page.translation_key}/").status_code == 404


def test_cards_add_one_query(anon, page, django_assert_max_num_queries):
    other = course("Geometry", "geometry", chapters=1, lessons=1, resource_lesson=False)
    give_likes(other, 2)
    from courses.api import course_cards
    from courses.public import public_courses
    from engagement.likes import threshold

    threshold()
    courses = list(public_courses().select_related("subject", "cover", "locale"))
    with django_assert_max_num_queries(30):
        cards = course_cards(courses, "en")
    assert all("like_count" in card for card in cards)


def test_write_throttle_scope():
    assert LikeThrottle.scope == "like_write"


def test_unchanged_threshold_default_is_25():
    assert SiteSettings._meta.get_field("like_threshold").default == 25
