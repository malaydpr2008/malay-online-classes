"""FR-022 / US5-7: translators create the Hindi version with wagtail-localize; text is translated,
structure and options stay in sync with the English page."""

import pytest
from django.test import Client
from wagtail.models import Locale
from wagtail_localize.models import StringSegment, StringTranslation, Translation
from wagtail_localize.operations import TranslationCreator

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from cms.models import StandardPage

from .factories import OPTIONS, build_site, rich_text

pytestmark = pytest.mark.django_db


def resolve(path: str, locale: str):
    return Client().get("/api/v1/cms/pages/resolve/", {"path": path, "locale": locale}).json()


def test_localize_translation_of_a_standard_page(django_capture_on_commit_callbacks):
    site = build_site()
    editor, _ = make_user("translator@x.com", role=roles.CONTENT_EDITOR)
    page = StandardPage(
        title="Our goals",
        slug="goals",
        body=[
            {
                "type": "heading",
                "value": {"title": "Why we teach", "options": {**OPTIONS, "theme": "brand"}},
            },
            rich_text("<p>Free courses for everyone.</p>"),
        ],
    )
    site["home"].add_child(instance=page)
    page.save_revision().publish()
    assert resolve("/goals", "hi")["fallback"] is True

    hi = Locale.objects.get(language_code="hi")
    TranslationCreator(editor, [hi]).create_translations(page)
    translation = Translation.objects.get(source__object_id=page.translation_key, target_locale=hi)
    hindi = {
        "Our goals": "हमारे लक्ष्य",
        "Why we teach": "हम क्यों पढ़ाते हैं",
        "Free courses for everyone.": "सबके लिए मुफ़्त कोर्स।",
    }
    for segment in StringSegment.objects.filter(source=translation.source).select_related("string"):
        StringTranslation.objects.create(
            translation_of=segment.string,
            locale=hi,
            context=segment.context,
            data=hindi.get(segment.string.data, segment.string.data),
        )
    # wagtail-localize publishes on commit
    with django_capture_on_commit_callbacks(execute=True):
        translation.save_target(user=editor, publish=True)

    data = resolve("/goals", "hi")
    assert data["fallback"] is False and data["content_locale"] == "hi"
    assert data["title"] == "हमारे लक्ष्य"
    heading, prose = data["body"]
    assert heading["value"]["title"] == "हम क्यों पढ़ाते हैं"
    assert (
        heading["value"]["options"]["theme"] == "brand"
    )  # options are synchronised, not translated
    assert "सबके लिए मुफ़्त कोर्स।" in prose["value"]["body"]
    assert {t["locale"] for t in data["translations"]} == {"en", "hi"}
