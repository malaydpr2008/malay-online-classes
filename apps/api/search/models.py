"""The search index (slice 010, data-model.md). Derived data only: `search_index --rebuild`
recreates it.

Rows are addressed by ``(kind, key, locale)``: ``key`` is the content's ``translation_key``, shared
by its language versions (as engagement targets and progress are). Visibility is never decided here;
reads pass candidates through the public rules (research R7).
"""

from __future__ import annotations

from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.db import models
from pgvector.django import HnswIndex, VectorField

DIM = 384


class Kind(models.TextChoices):
    COURSE = "course", "Course"
    LESSON = "lesson", "Lesson"
    QUESTION = "question", "Question"
    PATH = "path", "Learning path"
    ARTICLE = "article", "Article"


class Locale(models.TextChoices):
    EN = "en", "English"
    HI = "hi", "Hindi"


class SearchDocument(models.Model):
    """Word index: one row per public item and language (research R2, R3)."""

    kind = models.CharField(max_length=16, choices=Kind.choices)
    key = models.UUIDField()
    locale = models.CharField(max_length=5, choices=Locale.choices)
    object_id = models.PositiveIntegerField(help_text="Page or snippet id of this language version")
    course_key = models.UUIDField(null=True, blank=True, help_text="Lessons: their course's key")
    vector = SearchVectorField()
    embed_hash = models.CharField(max_length=64, help_text="SHA-256 of the passage text")
    embed_attempts = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["kind", "key", "locale"], name="search_document_item")
        ]
        indexes = [
            GinIndex(fields=["vector"], name="search_document_vector"),
            models.Index(fields=["kind", "locale"], name="search_document_kind"),
        ]

    def __str__(self) -> str:
        return f"{self.kind}:{self.key}:{self.locale}"


class SearchTerm(models.Model):
    """Typo lexicon: every distinct word in the index, trigram-indexed (research R3)."""

    word = models.CharField(max_length=64)
    locale = models.CharField(max_length=5, choices=Locale.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["word", "locale"], name="search_term_word")]
        indexes = [
            GinIndex(fields=["word"], name="search_term_trgm", opclasses=["gin_trgm_ops"]),
            # same-first-letter candidates for swapped letters (`LIKE 'p%'`, research R3)
            models.Index(
                fields=["word"], name="search_term_prefix", opclasses=["varchar_pattern_ops"]
            ),
        ]

    def __str__(self) -> str:
        return self.word


class SearchEmbedding(models.Model):
    """Meaning index: the `EMBEDDING` table of docs/03-domain-model.md (research R4, R5)."""

    kind = models.CharField(max_length=16, choices=Kind.choices)
    key = models.UUIDField()
    locale = models.CharField(max_length=5, choices=Locale.choices)
    embedding = VectorField(dimensions=DIM)
    embed_hash = models.CharField(max_length=64)
    model = models.CharField(max_length=64)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["kind", "key", "locale"], name="search_embedding_item")
        ]
        indexes = [
            HnswIndex(
                fields=["embedding"],
                name="search_embedding_hnsw",
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            )
        ]

    def __str__(self) -> str:
        return f"{self.kind}:{self.key}:{self.locale}"
