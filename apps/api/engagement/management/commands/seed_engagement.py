"""Demo data for slice 006 (quickstart.md, E2E). Development and CI only. Idempotent.

Makes one course with 24 likes and one with 25, and a discussion with replies, a report and a held
comment. `--comments N` adds a long discussion for timing (SC-007). Run after seed_courses.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand, CommandError

from courses.models import CoursePage, Instructor
from courses.public import public_courses
from engagement.models import Comment, Like, Report

DOMAIN = "seed.example.com"


class Command(BaseCommand):
    help = "Seed likes and a discussion (development and CI only)"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--comments", type=int, default=0, help="Add a long discussion")
        parser.add_argument(
            "--link-instructor", default="", help="Link this account to the seeded instructor"
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if getattr(settings, "MOC_ENFORCE_PROD_CHECKS", False):
            raise CommandError("seed_engagement never runs in production")
        if options["link_instructor"]:
            self._link_instructor(options["link_instructor"])
            return
        courses = list(public_courses().exclude(format="masterclass").order_by("path")[:3])
        if len(courses) < 2:
            raise CommandError("Run seed_courses first: this needs two public courses")
        people = [self._person(n) for n in range(25)]
        self._likes(courses[0], people[:24])
        self._likes(courses[1], people)
        self._discussion(courses[0], people)
        if options["comments"]:
            self._long_discussion(courses[-1], people[0], options["comments"])
        self.stdout.write(
            self.style.SUCCESS(
                f"Likes: {courses[0].slug} = 24, {courses[1].slug} = 25. Discussion on "
                f"{courses[0].slug}."
            )
        )

    def _link_instructor(self, email: str) -> None:
        user = get_user_model().objects.get(email=email)
        Instructor.objects.update(user=user)

    def _person(self, n: int) -> Any:
        users = get_user_model()
        user, created = users.objects.get_or_create(
            email=f"learner{n}@{DOMAIN}", defaults={"full_name": f"Seed Learner{n}"}
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        return user

    def _ref(self, course: CoursePage) -> dict[str, Any]:
        return {
            "content_type": ContentType.objects.get_for_model(CoursePage),
            "object_id": course.pk,
        }

    def _likes(self, course: CoursePage, people: list[Any]) -> None:
        for person in people:
            Like.objects.get_or_create(user=person, **self._ref(course))

    def _discussion(self, course: CoursePage, people: list[Any]) -> None:
        ref = self._ref(course)
        if Comment.objects.filter(author__in=people, **ref).exists():
            return
        first = Comment.objects.create(author=people[0], text="This chapter really helped.", **ref)
        Comment.objects.create(author=people[1], parent=first, text="Same here, thank you!", **ref)
        reported = Comment.objects.create(author=people[2], text="Buy followers here", **ref)
        Report.objects.create(comment=reported, reporter=people[3], reason=Report.Reason.SPAM)
        Comment.objects.create(
            author=people[4],
            text="A flagged comment waiting for review",
            state=Comment.State.HELD,
            held_reason=Comment.HeldReason.PROFANITY,
            flagged_words=["example"],
            **ref,
        )

    def _long_discussion(self, course: CoursePage, person: Any, total: int) -> None:
        ref = self._ref(course)
        missing = total - Comment.objects.filter(author=person, **ref).count()
        if missing > 0:
            Comment.objects.bulk_create(
                Comment(author=person, text=f"Seed comment number {n}", **ref)
                for n in range(missing)
            )
