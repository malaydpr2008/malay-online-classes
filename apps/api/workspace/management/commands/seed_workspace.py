"""Demo data for the staff workspace (slice 015 quickstart). Development and CI only. Idempotent.

Gives the first public course a known pattern of progress (10 Learners start, 6 go past the second
lesson, 3 finish) and adds a failed video and an open sync problem, so every "Needs your
attention" kind has something waiting (comments, questions and donation reports come from
seed_engagement, seed_qa and seed_donations). `--volume` adds 10,000 Learners and about 500,000
progress records for the timing check (SC-002, `just workspace-load`). Run after seed_courses.
"""

from __future__ import annotations

import random
from datetime import timedelta
from typing import Any

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.seeding import refuse_in_production
from courses.models import CoursePage
from courses.public import public_courses, public_lessons
from learning.models import LessonProgress
from videos.models import Status, VideoAsset
from ytsync.models import ProblemKind, SyncProblem

DOMAIN = "seed.example.com"
PATTERN_COURSE = "algebra-basics"
VOLUME_LEARNERS = 10_000
VOLUME_ROWS = 500_000
BATCH = 5_000


class Command(BaseCommand):
    help = "Seed workspace demo data: patterned progress and waiting work (development and CI only)"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--volume", action="store_true", help="Add 10,000 Learners and ~500,000 records"
        )
        parser.add_argument(
            "--hindi",
            type=int,
            default=0,
            metavar="N",
            help="Add N English pages with Hindi versions, 1 in 10 behind (slice 018c timing)",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("seed_workspace")
        course = (
            public_courses().filter(slug=PATTERN_COURSE).first()
            or public_courses().order_by("path").first()
        )
        if course is None:
            raise CommandError("Run seed_courses first: this needs a public course")
        started = self._pattern(course)
        self._waiting_work()
        if options["volume"]:
            self._volume()
        if options["hindi"]:
            self._hindi_volume(options["hindi"])
        cache.clear()  # the five-minute workspace numbers
        self.stdout.write(
            self.style.SUCCESS(
                f"{course.slug}: {started} Learners started (pattern 10 / 6 / 3). "
                "One failed video and one sync problem are waiting."
            )
        )

    def _person(self, name: str) -> Any:
        user, created = get_user_model().objects.get_or_create(
            email=f"{name}@{DOMAIN}", defaults={"full_name": name.replace("-", " ").title()}
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        return user

    def _touch(self, user: Any, lesson: Any, done: bool) -> None:
        now = timezone.now()
        LessonProgress.objects.update_or_create(
            user=user,
            lesson=lesson,
            defaults={
                "percent": 100 if done else 40,
                "completed_at": now if done else None,
                "last_touched_at": now,
            },
        )

    def _pattern(self, course: CoursePage) -> int:
        lessons = public_lessons(course)
        if len(lessons) < 3:
            raise CommandError(f"{course.slug} needs at least three public lessons")
        first, second, rest = lessons[0], lessons[1], lessons[2:]
        for index in range(10):
            user = self._person(f"workspace-learner-{index}")
            self._touch(user, first, done=True)
            self._touch(user, second, done=index < 6)
            if index < 6:
                for lesson in rest:
                    self._touch(user, lesson, done=index < 3)
        return 10

    def _waiting_work(self) -> None:
        VideoAsset.objects.get_or_create(
            title="Workspace demo: failed upload", defaults={"status": Status.FAILED}
        )
        SyncProblem.objects.get_or_create(
            kind=ProblemKind.YOUTUBE_OUTAGE,
            link=None,
            item=None,
            cleared_at=None,
            defaults={"detail": "Workspace demo: a problem that is still open"},
        )

    def _hindi_volume(self, count: int) -> None:
        """`count` English pages under the English home, each with a published Hindi version; a
        person publishes every tenth English page again, so a tenth are Hindi to update."""
        from wagtail.models import Locale

        from cms.models import HomePage, StandardPage

        home = HomePage.objects.filter(locale__language_code="en").first()
        if home is None:
            raise CommandError("Run seed_cms first: this needs the English home page")
        person, _ = get_user_model().objects.get_or_create(
            email=f"hindi-volume@{DOMAIN}", defaults={"full_name": "Hindi Volume Editor"}
        )
        hindi = Locale.objects.get(language_code="hi")
        made = 0
        for number in range(count):
            slug = f"hindi-vol-{number}"
            existing = StandardPage.objects.filter(slug=slug, locale=home.locale).first()
            if existing is not None:
                done = StandardPage.objects.filter(
                    translation_key=existing.translation_key, locale=hindi, live=True
                ).exists()
                if done:
                    continue
                existing.delete()  # half made by an interrupted run
            page = StandardPage(title=f"Volume page {number}", slug=slug)
            home.add_child(instance=page)
            # Published as a person, so Wagtail logs it as one; the seed's person has no role
            self._publish(page, person)
            translation = page.copy_for_translation(hindi).specific
            translation.title = f"वॉल्यूम पेज {number}"
            self._publish(translation, person)
            if number % 10 == 0:
                self._publish(StandardPage.objects.get(pk=page.pk), person)
            made += 1
        self.stdout.write(f"Hindi volume: {made} page pairs added ({count} wanted).")

    @staticmethod
    def _publish(page: Any, person: Any) -> None:
        page.save_revision(user=person).publish(user=person, skip_permission_checks=True)

    def _volume(self) -> None:
        users = get_user_model()
        existing = users.objects.filter(email__startswith="volume-").count()
        if existing < VOLUME_LEARNERS:
            fresh = [
                users(email=f"volume-{n}@{DOMAIN}", full_name=f"Volume Learner {n}")
                for n in range(existing, VOLUME_LEARNERS)
            ]
            users.objects.bulk_create(fresh, batch_size=BATCH)
        people = list(
            users.objects.filter(email__startswith="volume-").values_list("pk", flat=True)
        )
        lessons = [lesson.pk for course in public_courses() for lesson in public_lessons(course)]
        if not lessons:
            raise CommandError("No public lesson to record progress on")
        have = LessonProgress.objects.filter(user_id__in=people).count()
        missing = max(0, VOLUME_ROWS - have)
        per_person = max(1, min(len(lessons), VOLUME_ROWS // len(people)))
        rng = random.Random(15)  # noqa: S311  (demo data, not security)
        now = timezone.now()
        rows: list[LessonProgress] = []
        made = 0
        for person in people:
            if made >= missing:
                break
            for lesson in rng.sample(lessons, per_person):
                moment = now - timedelta(days=rng.randint(0, 120), minutes=rng.randint(0, 1439))
                done = rng.random() < 0.6
                rows.append(
                    LessonProgress(
                        user_id=person,
                        lesson_id=lesson,
                        percent=100 if done else rng.randint(5, 95),
                        completed_at=moment if done else None,
                        last_touched_at=moment,
                    )
                )
            made += per_person
            if len(rows) >= BATCH:
                LessonProgress.objects.bulk_create(rows, ignore_conflicts=True)
                rows = []
        if rows:
            LessonProgress.objects.bulk_create(rows, ignore_conflicts=True)
        total = LessonProgress.objects.filter(user_id__in=people).count()
        self.stdout.write(
            f"Volume: {len(people)} Learners, {total} progress records on {len(lessons)} lessons "
            f"(at most one record per Learner and lesson)."
        )
