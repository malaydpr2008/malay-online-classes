"""Generate the SC-002 library for timing search (slice 010, research R13). Dev and CI only.

    manage.py seed_search_volume [--courses 500] [--lessons 5000] [--questions 1000]

Creates live English courses (one chapter each, lessons spread evenly) with generated text, adds
Questions through ``seed_qa --questions``, indexes everything, then gives each item a Hindi index
row and random normalised embeddings (real embeddings would take minutes and don't change
timing). Idempotent by slug prefix `vol-`: a second run tops up to the requested numbers. A later
`search_index --rebuild` drops the generated Hindi rows (the pages have no Hindi version): re-run
this command before timing.
"""

from __future__ import annotations

import random
from typing import Any

import numpy as np
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError, CommandParser

from core.seeding import refuse_in_production
from courses.models import ChapterPage, CoursePage, LessonPage
from courses.public import courses_index, public_courses, public_subjects
from courses.seed_content import rich as rich_text
from qa.models import QuestionPage
from search import indexing
from search.documents import Version, words
from search.embedder import DIM, model_id
from search.models import SearchDocument, SearchEmbedding, SearchTerm

EN_WORDS = [
    "algebra",
    "equation",
    "variable",
    "fraction",
    "triangle",
    "area",
    "angle",
    "python",
    "loop",
    "function",
    "list",
    "string",
    "number",
    "graph",
    "speed",
    "velocity",
    "force",
    "energy",
    "cell",
    "plant",
    "photosynthesis",
    "exam",
    "revision",
    "practice",
    "example",
    "problem",
    "solve",
    "simplify",
    "factor",
    "expression",
    "term",
    "bracket",
    "power",
    "zero",
    "negative",
    "integer",
    "decimal",
    "percent",
    "ratio",
    "geometry",
    "circle",
    "radius",
    "probability",
    "chart",
    "data",
    "science",
    "history",
    "map",
    "grammar",
    "essay",
    "reading",
    "writing",
]
HI_WORDS = [
    "बीजगणित",
    "समीकरण",
    "चर",
    "भिन्न",
    "त्रिभुज",
    "क्षेत्रफल",
    "कोण",
    "पायथन",
    "लूप",
    "फ़ंक्शन",
    "संख्या",
    "वेग",
    "बल",
    "ऊर्जा",
    "कोशिका",
    "पौधा",
    "परीक्षा",
    "अभ्यास",
    "उदाहरण",
    "प्रश्न",
    "हल",
    "सरल",
    "व्यंजक",
    "पद",
    "कोष्ठक",
    "घात",
    "शून्य",
    "ऋणात्मक",
    "दशमलव",
    "प्रतिशत",
    "अनुपात",
    "वृत्त",
]


def text(rng: random.Random, vocabulary: list[str], n: int) -> str:
    return " ".join(rng.choice(vocabulary) for _ in range(n))


class Command(BaseCommand):
    help = "Generate a large search library for timing (development and CI only)"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--courses", type=int, default=500)
        parser.add_argument("--lessons", type=int, default=5000)
        parser.add_argument("--questions", type=int, default=1000)
        parser.add_argument("--seed", type=int, default=10)

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("seed_search_volume")
        if not (settings.DEBUG or settings.SEARCH_ALLOW_VOLUME):
            raise CommandError(
                "seed_search_volume needs DEBUG or SEARCH_ALLOW_VOLUME (never production)"
            )
        rng = random.Random(options["seed"])  # noqa: S311  # generated test text, not security
        index = courses_index()
        subjects = list(public_subjects())
        if index is None or not subjects:
            raise CommandError("Run seed_cms and seed_courses first")
        template = public_courses().exclude(slug__startswith="vol-").first()
        if template is None:
            raise CommandError(
                "Run seed_courses first: generated courses copy its cover and outcomes"
            )
        self.template = template
        per_course = max(1, options["lessons"] // max(1, options["courses"]))
        existing = CoursePage.objects.filter(slug__startswith="vol-").count()
        for n in range(existing, options["courses"]):
            self._course(index, n, per_course, rng, rng.choice(subjects))
            if (n + 1) % 50 == 0:
                self.stdout.write(f"courses {n + 1}/{options['courses']}")
        have = QuestionPage.objects.filter(slug__startswith="volume-q").count()
        if have < options["questions"]:
            call_command("seed_qa", questions=options["questions"] - have)
        self.stdout.write("indexing…")
        # no embedding tasks while generating: the worker would embed rows this command is still
        # writing (random vectors are the point: real ones take minutes and change no timing)
        indexing.on_pending = None
        indexing.rebuild(progress=self.stdout.write)
        self._hindi_rows_and_vectors(rng)
        self.stdout.write(self.style.SUCCESS(f"documents: {SearchDocument.objects.count()}"))

    def _course(self, index: Any, n: int, lessons: int, rng: random.Random, subject: Any) -> None:
        course = CoursePage(
            title=f"{text(rng, EN_WORDS, 2).title()} course {n}",
            slug=f"vol-{n:04d}",
            subject=subject,
            short_description=text(rng, EN_WORDS, 12),
            cover=self.template.cover,
            cover_alt="Generated course",
            outcomes=self.template.outcomes.raw_data,
            format="text",
            lesson_count=lessons,
            total_minutes=lessons * 8,
            live=True,
        )
        index.add_child(instance=course)
        chapter = ChapterPage(title="Chapter 1", slug="chapter-1", live=True)
        course.add_child(instance=chapter)
        for m in range(lessons):
            body = [rich_text(f"<p>{text(rng, EN_WORDS, 120)}</p>")]
            lesson = LessonPage(
                title=text(rng, EN_WORDS, 4).capitalize(),
                slug=f"lesson-{m}",
                body=body,
                duration_minutes=8,
                live=True,
            )
            chapter.add_child(instance=lesson)

    def _hindi_rows_and_vectors(self, rng: random.Random) -> None:
        """A Hindi row for every English document, and random vectors where none exist."""
        english = SearchDocument.objects.filter(locale="en")
        have_hi = set(SearchDocument.objects.filter(locale="hi").values_list("kind", "key"))
        new_rows = [
            SearchDocument(
                kind=doc.kind,
                key=doc.key,
                locale="hi",
                object_id=doc.object_id,
                course_key=doc.course_key,
                vector="",
                embed_hash=doc.embed_hash,
            )
            for doc in english.iterator()
            if (doc.kind, doc.key) not in have_hi
        ]
        SearchDocument.objects.bulk_create(new_rows, batch_size=1000)
        for doc in new_rows:
            hindi = text(rng, HI_WORDS, 60)
            SearchDocument.objects.filter(kind=doc.kind, key=doc.key, locale="hi").update(
                # same weighting as real Hindi rows
                vector=indexing._vector(
                    Version(locale="hi", object_id=doc.object_id, a=hindi[:40], c=hindi)
                )
            )
        SearchTerm.objects.bulk_create(
            [SearchTerm(word=w, locale="hi") for w in set(words(" ".join(HI_WORDS)))],
            ignore_conflicts=True,
        )
        model = model_id() or "fake"
        np_rng = np.random.default_rng(rng.randrange(2**32))
        embedded = set(SearchEmbedding.objects.values_list("kind", "key", "locale"))
        batch = []
        for doc in SearchDocument.objects.iterator():
            if (doc.kind, doc.key, doc.locale) in embedded:
                continue
            vector = np_rng.normal(size=DIM).astype(np.float32)
            vector /= np.linalg.norm(vector)
            batch.append(
                SearchEmbedding(
                    kind=doc.kind,
                    key=doc.key,
                    locale=doc.locale,
                    embedding=vector.tolist(),
                    embed_hash=doc.embed_hash,
                    model=model,
                )
            )
            if len(batch) == 1000:
                SearchEmbedding.objects.bulk_create(batch, ignore_conflicts=True)
                batch = []
        SearchEmbedding.objects.bulk_create(batch, ignore_conflicts=True)
