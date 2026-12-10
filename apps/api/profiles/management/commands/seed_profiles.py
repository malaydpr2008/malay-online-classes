"""Demo members with profile answers (slice 019 quickstart). Development and CI only. Idempotent.

Creates 40 members `member-NN@seed.example.com` (5 of them without a phone, 3 of those chose
Later on the card) with varied answers to the starting questions, so the Learners report's profile
filters and CSV have something to show. `--volume N` adds N generated members in bulk
(`member-vNNNNN@…`) for the timing check. Members already there are left as they are.
"""

from __future__ import annotations

import random
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.seeding import refuse_in_production
from profiles import selectors
from profiles.models import ProfileAnswer, ProfileQuestion
from telegram.models import TelegramAccount

DOMAIN = "seed.example.com"
PASSWORD = "Seed-member-2026"  # noqa: S105  (demo accounts, dev and CI only)
MEMBERS = 40
NO_PHONE = 5
CITIES = ["Dungarpur", "Udaipur", "Banswara", "Sagwara", "Jaipur", "Ahmedabad", "Delhi", ""]
SCHOOLS = ["Shreeji Tutorials", "Govt. Senior Secondary School", "St. Paul's School", "MLSU", ""]
WANTS = ["Algebra for board exams", "Spoken English", "Python", "Physics numericals", ""]
FIRST = ["Aarav", "Diya", "Kabir", "Meera", "Rohan", "Saanvi", "Vihaan", "Anaya", "Arjun", "Isha"]
LAST = ["Patel", "Joshi", "Meena", "Sharma", "Jain", "Trivedi", "Pandya", "Rawal"]
BATCH = 2_000
TELEGRAM_MEMBERS = 10


class Command(BaseCommand):
    help = "Seed 40 demo members with profile answers (development and CI only)"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--volume", type=int, default=0, metavar="N", help="Add N members")

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("seed_profiles")
        questions = {question.key: question for question in selectors.questions()}
        offered = {
            key: [choice.key for choice in selectors.choices_for(question, "en")]
            for key, question in questions.items()
        }
        rng = random.Random(19)  # noqa: S311  (demo data, not security)
        password = make_password(PASSWORD)
        made = self._members(
            [f"member-{n:02d}" for n in range(1, MEMBERS + 1)], password, rng, with_phone=True
        )
        if options["volume"]:
            names = [f"member-v{n:05d}" for n in range(1, options["volume"] + 1)]
            made += self._members(names, password, rng, with_phone=False)
        self._telegram([user for user in made if user.phone][:TELEGRAM_MEMBERS])
        rows = [answer for user in made for answer in self._answers(user, questions, offered, rng)]
        ProfileAnswer.objects.bulk_create(rows, batch_size=BATCH, ignore_conflicts=True)
        self.stdout.write(f"seed_profiles: {len(made)} members added, {len(rows)} answers")

    def _telegram(self, members: list[Any]) -> None:
        """Some demo members connected to Telegram, in every state (slice 020 US4)."""
        now = timezone.now()
        for index, user in enumerate(members):
            if index % 2 == 0:
                user.verified_phone, user.phone_verified_at = user.phone, now
                user.save(update_fields=["verified_phone", "phone_verified_at"])
            TelegramAccount.objects.create(
                user=user,
                tg_user_id=900_000_000 + user.pk,
                first_name=user.full_name.split(" ")[0],
                updates_off_at=now if index == 1 else None,
                blocked_at=now if index == 3 else None,
            )

    def _members(
        self, names: list[str], password: str, rng: random.Random, *, with_phone: bool
    ) -> list[Any]:
        User = get_user_model()
        emails = [f"{name}@{DOMAIN}" for name in names]
        existing = set(User.objects.filter(email__in=emails).values_list("email", flat=True))
        now = timezone.now()
        new = []
        for index, email in enumerate(emails):
            if email in existing:
                continue
            phoneless = not with_phone or index < NO_PHONE
            new.append(
                User(
                    email=email,
                    password=password,
                    full_name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                    phone="" if phoneless else f"+9198{rng.randrange(10**8):08d}",
                    bio=rng.choice(["", "", "Class 10 student who likes maths.", "Parent of two."]),
                    phone_prompt_later_at=now if with_phone and index < 3 else None,
                )
            )
        return User.objects.bulk_create(new, batch_size=BATCH)

    def _answers(
        self,
        user: Any,
        questions: dict[str, ProfileQuestion],
        offered: dict[str, list[str]],
        rng: random.Random,
    ) -> list[ProfileAnswer]:
        if rng.random() < 0.15:
            return []  # some members answer nothing at all (D6)
        picked: dict[str, str | list[str]] = {
            "city": rng.choice(CITIES),
            "school": rng.choice(SCHOOLS),
            "want-to-learn": rng.choice(WANTS),
        }
        for key in ("state", "i-am", "class", "heard-from"):
            if offered.get(key) and rng.random() < 0.8:
                picked[key] = [rng.choice(offered[key][:12] if key == "state" else offered[key])]
        if offered.get("subjects"):
            picked["subjects"] = rng.sample(offered["subjects"], k=min(2, len(offered["subjects"])))
        rows = []
        for key, value in picked.items():
            question = questions.get(key)
            if question is None or not value:
                continue
            if question.kind == ProfileQuestion.Kind.TEXT:
                rows.append(ProfileAnswer(user=user, question=question, text=str(value)))
            else:
                rows.append(ProfileAnswer(user=user, question=question, choices=list(value)))
        return rows
