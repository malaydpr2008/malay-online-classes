"""Demo data for slice 007 (quickstart.md, E2E). Development and CI only. Idempotent.

Makes the answers section, 30 published Questions across subjects and tags (every third one in
Hindi too, the first with 25 likes), and one learner's suggestions in every status.
`--questions N` adds plain published Questions for timing (SC-004). `--hindi-only` (slice 018d)
adds `hindi-sample-question`, written only in Hindi (demo-q02 and the others without a Hindi
version are the English-only ones). Run after seed_videos.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from wagtail.models import Locale

from cms.site_setup import ensure_translation
from courses.models import Subject, Tag
from courses.public import public_subjects
from engagement.models import Like
from qa.models import AnswersIndexPage, QuestionPage, QuestionSuggestion, QuestionTag
from qa.site_setup import ensure_answers_index
from videos.models import VideoAsset

DOMAIN = "seed.example.com"
LEARNER = f"asker@{DOMAIN}"
TOPICS = [
    ("What is a fraction, really?", "भिन्न असल में क्या है?"),
    ("How do I add fractions with different denominators?", "अलग हर वाली भिन्नें कैसे जोड़ें?"),
    ("Why is any number to the power zero equal to one?", "शून्य घात का उत्तर एक क्यों?"),
    ("What is the difference between speed and velocity?", "चाल और वेग में क्या अंतर है?"),
    ("How should I revise for a board exam in one month?", "बोर्ड परीक्षा की तैयारी कैसे करें?"),
    ("Why do we need negative numbers?", "ऋणात्मक संख्याओं की ज़रूरत क्यों है?"),
    ("What is photosynthesis in simple words?", "प्रकाश संश्लेषण आसान शब्दों में क्या है?"),
    ("How do I find the area of a triangle without its height?", "ऊँचाई के बिना त्रिभुज का क्षेत्रफल?"),
    ("What does a variable mean in algebra?", "बीजगणित में चर का क्या मतलब है?"),
    ("Is zero an even number?", "क्या शून्य सम संख्या है?"),
]  # fmt: skip
TAGS = {"board-exam": "Board exam", "ncert": "NCERT", "basics": "Basics"}
HINDI_SAMPLE = "hindi-sample-question"
HINDI_ANSWER = "<p>हाँ: पेज बताता है कि यह किस भाषा में है।</p>"
ANSWER = "<p>The short version: watch the video, then try the two practice problems below.</p>"


class Command(BaseCommand):
    help = "Seed the answers section, Questions and suggestions (development and CI only)"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--questions", type=int, default=0, help="Add N more Questions")
        parser.add_argument(
            "--hindi-only", action="store_true", help="Add a Question written only in Hindi"
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if getattr(settings, "MOC_ENFORCE_PROD_CHECKS", False):
            raise CommandError("seed_qa never runs in production")
        videos = [v for v in VideoAsset.objects.order_by("pk") if v.is_playable]
        subjects = list(public_subjects().order_by("sort_order", "name"))
        if not videos or not subjects:
            raise CommandError("Run seed_courses and seed_videos first: this needs videos")
        index = ensure_answers_index()
        english = Locale.objects.get(language_code="en")
        tags = [
            Tag.objects.get_or_create(slug=slug, locale=english, defaults={"name": name})[0]
            for slug, name in TAGS.items()
        ]
        made = []
        for n in range(30):
            en, hi = TOPICS[n % len(TOPICS)]
            title = en if n < len(TOPICS) else f"{en} (part {n // len(TOPICS) + 1})"
            slug = f"demo-q{n + 1:02d}"
            video, subject = videos[n % len(videos)], subjects[n % len(subjects)]
            page = self._question(index, slug, title, video, subject, tags[: 1 + n % 3], 30 - n)
            if n % 3 == 0:
                ensure_translation(page, "hi", title=hi if n < len(TOPICS) else f"{hi} ({n})",
                                   question="इसे एक आसान उदाहरण से समझाइए।")  # fmt: skip
            made.append(page)
        self._likes(made[0], 25)
        self._suggestions(subjects[0], made[1])
        if options["hindi_only"]:
            self._hindi_only(index, videos[0], subjects[0])
        if options["questions"]:
            self._volume(index, videos[0], subjects, tags, options["questions"])
        self.stdout.write(
            self.style.SUCCESS(
                f"Answers: {QuestionPage.objects.filter(live=True).count()} live Question pages; "
                f"suggestions by {LEARNER} in every status."
            )
        )

    def _question(self, index: Any, slug: str, title: str, video: VideoAsset, subject: Any,
                  tags: list[Tag], days: int) -> QuestionPage:  # fmt: skip
        found = QuestionPage.objects.filter(slug=slug, locale__language_code="en").first()
        if found is not None:
            return found
        page = QuestionPage(
            title=title,
            slug=slug,
            question=f"{title} Please explain with a simple example I can try myself.",
            video=video,
            subject=subject,
            answer=[{"type": "rich_text", "value": {"body": ANSWER,
                     "options": {"theme": "default", "spacing": "md", "width": "narrow",
                                 "anchor_id": "", "visible_on": "all"}}}],
        )  # fmt: skip
        page.question_tags = [QuestionTag(tag=t) for t in tags]
        index.add_child(instance=page)
        page.save_revision().publish()
        QuestionPage.objects.filter(pk=page.pk).update(
            first_published_at=timezone.now() - timedelta(days=days)
        )
        page.refresh_from_db()
        return page

    def _hindi_only(self, index: Any, video: VideoAsset, subject: Any) -> None:
        """A Question in the Hindi Answers section with no English version (slice 018d US2)."""
        hindi = Locale.objects.get(language_code="hi")
        section = AnswersIndexPage.objects.filter(
            translation_key=index.translation_key, locale=hindi
        ).first()
        if section is None or QuestionPage.objects.filter(slug=HINDI_SAMPLE, locale=hindi).exists():
            return
        served = (
            Subject.objects.filter(translation_key=subject.translation_key, locale=hindi).first()
            or subject
        )
        page = QuestionPage(
            title="क्या केवल हिंदी में लिखा प्रश्न सबको दिखता है?",
            slug=HINDI_SAMPLE,
            locale=hindi,
            question="यह प्रश्न केवल हिंदी में लिखा गया है। अंग्रेज़ी पढ़ने वाले भी इसे देख सकते हैं।",
            video=video,
            subject=served,
            answer=[{"type": "rich_text", "value": {"body": HINDI_ANSWER,
                     "options": {"theme": "default", "spacing": "md", "width": "narrow",
                                 "anchor_id": "", "visible_on": "all"}}}],
        )  # fmt: skip
        section.add_child(instance=page)
        page.save_revision().publish()

    def _likes(self, page: QuestionPage, total: int) -> None:
        users = get_user_model()
        ref = {
            "content_type": ContentType.objects.get_for_model(QuestionPage),
            "object_id": page.pk,
        }
        for n in range(total):
            user, created = users.objects.get_or_create(
                email=f"learner{n}@{DOMAIN}", defaults={"full_name": f"Seed Learner{n}"}
            )
            if created:
                user.set_unusable_password()
                user.save(update_fields=["password"])
            Like.objects.get_or_create(user=user, **ref)

    def _suggestions(self, subject: Any, answered_by: QuestionPage) -> None:
        users = get_user_model()
        user, created = users.objects.get_or_create(
            email=LEARNER, defaults={"full_name": "Meera Joshi"}
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        if QuestionSuggestion.objects.filter(user=user).exists():
            return
        S = QuestionSuggestion.Status
        rows: list[tuple[str, str, dict[str, Any]]] = [
            ("How do I convert a decimal into a fraction?", S.NEW, {}),
            ("Why does dividing by a fraction make a number bigger?", S.ACCEPTED, {}),
            ("How do I add fractions with unlike denominators?", S.ANSWERED,
             {"question": answered_by, "credit_consent": True}),
            ("Can you teach the whole of calculus in one video?", S.DECLINED,
             {"decline_reason": QuestionSuggestion.DeclineReason.OUT_OF_SCOPE,
              "staff_note": "Too big for one answer: watch for a calculus course instead."}),
            ("What is a prime number and why does it matter?", S.WITHDRAWN, {}),
        ]  # fmt: skip
        for title, status, extra in rows:
            QuestionSuggestion.objects.create(
                user=user, title=title, subject=subject, status=status, **extra
            )
        if answered_by.source_suggestion_id is None:
            answered = QuestionSuggestion.objects.get(user=user, status=S.ANSWERED)
            QuestionPage.objects.filter(translation_key=answered_by.translation_key).update(
                source_suggestion=answered
            )

    def _volume(self, index: Any, video: VideoAsset, subjects: list[Any], tags: list[Tag],
                total: int) -> None:  # fmt: skip
        """Live pages without revisions: fast enough for thousands, fine for timing."""
        existing = QuestionPage.objects.filter(slug__startswith="volume-q").count()
        now = timezone.now()
        for n in range(existing, total):
            en = TOPICS[n % len(TOPICS)][0]
            page = QuestionPage(
                title=f"{en} (volume {n})", slug=f"volume-q{n:05d}", live=True,
                question=f"{en} Asked again as number {n}.", video=video,
                subject=subjects[n % len(subjects)], first_published_at=now - timedelta(days=40),
                last_published_at=now,
            )  # fmt: skip
            page.question_tags = [QuestionTag(tag=tags[n % len(tags)])]
            index.add_child(instance=page)
