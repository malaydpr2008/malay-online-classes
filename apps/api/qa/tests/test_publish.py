"""US1: staff publish a Question with a video answer; Visitors watch it (FR-001 to FR-005)."""

import pytest
from wagtail.test.utils.form_data import inline_formset, nested_form_data, streamfield

from accounts.tests.test_admin_2fa import make_user
from courses.tests.factories import course, ready_video
from qa.models import AnswersIndexPage, QuestionPage
from qa.public import public_question, public_questions
from videos.models import Status, VideoAsset

from .factories import question, translate_question

pytestmark = pytest.mark.django_db
PUBLISH = {"action-publish": "action-publish"}


def form_for(page, user, **changes):
    form_class = QuestionPage.get_edit_handler().get_form_class()
    data = nested_form_data({
        "title": page.title, "slug": page.slug, "question": page.question,
        "video": page.video_id or "", "subject": page.subject_id, "answer": streamfield([]),
        "related_page": "", "question_tags": inline_formset([]), "comments": inline_formset([]),
        **changes,
    })  # fmt: skip
    return form_class(data, instance=page, parent_page=page.get_parent(), for_user=user)


@pytest.fixture
def editor():
    return make_user("qa-form@x.com")[0]


def test_a_question_with_a_ready_video_is_public(pages):
    page = question()
    found = public_question(page.slug)
    assert found is not None and found.pk == page.pk


@pytest.mark.parametrize("status", [Status.PROCESSING, Status.FAILED, Status.UPLOADED])
def test_publishing_waits_for_the_video(pages, editor, status):
    page = question()
    busy = VideoAsset.objects.create(title="busy", status=status)
    form = form_for(page, editor, video=busy.pk, **PUBLISH)
    assert not form.is_valid()
    assert "publish later" in str(form.errors["video"])
    assert form_for(page, editor, video=busy.pk).is_valid()  # a draft is fine


def test_publishing_needs_a_video(pages, editor):
    page = question(publish=False, video=None)
    form = form_for(page, editor, **PUBLISH)
    assert not form.is_valid()
    assert "video answer is needed" in str(form.errors["video"])


def test_a_question_without_a_playable_video_is_never_public(pages):
    page = question(publish=False, video=VideoAsset.objects.create(title="x", status=Status.FAILED))
    page.save_revision().publish()  # e.g. a workflow approval or scheduled publish
    assert not public_questions().filter(pk=page.pk).exists()


def test_title_slug_and_related_page_are_checked(pages, editor):
    page = question()
    form = form_for(page, editor, title="Short", slug="ab-अब")
    assert not form.is_valid()
    assert "10 to 150" in str(form.errors["title"])
    assert "English letters" in str(form.errors["slug"])
    form = form_for(page, editor, related_page=pages["about"].pk)
    assert not form.is_valid()
    assert "course or a lesson" in str(form.errors["related_page"])


def test_answers_section_slug_is_fixed(pages):
    index = AnswersIndexPage.objects.get(locale__language_code="en")
    index.slug = "faq"
    with pytest.raises(Exception, match="answers"):
        index.full_clean()


def test_detail_api_serves_the_video_in_both_languages(pages, anon):
    page = question()
    translate_question(page)
    en = anon.get(f"/api/v1/questions/{page.slug}/").json()
    assert en["title"] == page.title
    assert en["video"]["hls_url"].endswith("master.m3u8")
    assert en["path"] == f"/answers/{page.slug}"
    assert en["asked_by"] is None
    hi = anon.get(f"/api/v1/questions/{page.slug}/?locale=hi").json()
    assert hi["title"] == "भिन्न असल में क्या है?"
    assert hi["fallback"] is False
    assert {t["locale"] for t in hi["translations"]} == {"en", "hi"}


def test_untranslated_question_falls_back_to_english(pages, anon):
    page = question()
    hi = anon.get(f"/api/v1/questions/{page.slug}/?locale=hi").json()
    assert hi["title"] == page.title and hi["fallback"] is True


def test_related_course_shows_only_while_public(pages, anon):
    target = course(chapters=1, lessons=1, resource_lesson=False)
    page = question(related_page=target)
    data = anon.get(f"/api/v1/questions/{page.slug}/").json()
    assert data["related_content"]["kind"] == "course"
    assert data["related_content"]["course"]["slug"] == target.slug
    target.unpublish()
    data = anon.get(f"/api/v1/questions/{page.slug}/").json()
    assert data["related_content"] is None


def test_unpublished_question_is_not_found(pages, anon):
    page = question()
    page.unpublish()
    assert anon.get(f"/api/v1/questions/{page.slug}/").status_code == 404
    assert anon.get("/api/v1/questions/").json()["count"] == 0


def test_hindi_page_plays_the_english_video(pages, anon):
    """The video is synchronised: the API always reads it from the English source."""
    page = question()
    translate_question(page)
    other = ready_video(title="Other", stream_path="videos/other")
    page.video = other
    page.save_revision().publish()
    hi = anon.get(f"/api/v1/questions/{page.slug}/?locale=hi").json()
    assert "videos/other" in hi["video"]["hls_url"]


def test_renamed_question_redirects_from_its_old_address(pages, anon):
    page = question()
    page.slug = "what-is-a-fraction-explained"
    page.save_revision().publish()
    found = anon.get("/api/v1/redirects/resolve/", {"path": "/answers/what-is-a-fraction"})
    assert found.status_code == 200
    assert found.json()["to"] == "/answers/what-is-a-fraction-explained"
    page.unpublish()
    gone = anon.get("/api/v1/redirects/resolve/", {"path": "/answers/what-is-a-fraction"})
    assert gone.status_code == 404
