"""What each searchable item says, per language (slice 010, research R2).

For one item (kind + translation key) this module finds its public language versions and, for each,
the weighted text parts of the word index (A title, B summary, C body, D transcript) and the passage
text the meaning embedding is made from. It decides nothing about ranking.
"""

from __future__ import annotations

import hashlib
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from blog import public as blog_public
from courses.models import CoursePage, LearningPath, LessonPage, Tag, course_of
from courses.public import (
    localized_snippet,
    localized_snippets,
    public_courses,
    public_lessons_by_key,
    public_paths,
)
from courses.reading_time import stream_text
from qa.models import QuestionPage
from qa.public import public_questions

from .models import Kind

LANGUAGES = ("en", "hi")
PASSAGE_CHARS = 1500  # ≈ 400 e5 tokens of body text after the title and summary (research R4)


def tokens(text: str) -> list[str]:
    """Runs of letters, marks and digits, case-folded (as slice 007's search and Postgres's parser
    split text). Python's word-character class would cut Devanagari words at vowel signs."""
    out, current = [], []
    for char in unicodedata.normalize("NFC", text.casefold()):
        if unicodedata.category(char)[0] in "LMN":
            current.append(char)
        elif current:
            out.append("".join(current))
            current = []
    if current:
        out.append("".join(current))
    return out


def words(text: str) -> list[str]:
    """Lexicon words: 2 to 64 characters, not only digits."""
    return [w for w in tokens(text) if 2 <= len(w) <= 64 and not w.isdigit()]


def _join(*parts: Any) -> str:
    return " ".join(" ".join(str(p).split()) for p in parts if p)


@dataclass
class Version:
    """One language version of an item, ready for the index."""

    locale: str
    object_id: int
    a: str
    b: str = ""
    c: str = ""
    d: str = ""
    course_key: UUID | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def passage(self) -> str:
        return _join(self.a, self.b, self.c[:PASSAGE_CHARS])

    @property
    def embed_hash(self) -> str:
        return hashlib.sha256(self.passage.encode()).hexdigest()

    @property
    def all_words(self) -> set[str]:
        return set(words(_join(self.a, self.b, self.c, self.d)))


def _translations(model: type[Any], source: Any, *, pages: bool = True) -> dict[str, Any]:
    """The item's other live versions by language code (every language but `source`'s)."""
    qs = model.objects.filter(translation_key=source.translation_key).exclude(pk=source.pk)
    qs = qs.live() if pages else qs.filter(live=True)
    return {obj.locale.language_code: obj for obj in qs.select_related("locale")}


def _all(model: type[Any], source: Any, *, pages: bool = True) -> list[tuple[str, Any]]:
    """[(language, version)] for every live version of an item, the public (lead) row first: an
    item written only in Hindi is indexed in Hindi (slice 018d)."""
    own = (source.locale.language_code, source)
    return [own, *_translations(model, source, pages=pages).items()]


def _tag_names(tags: Iterable[Tag], language: str) -> str:
    tags = list(tags)
    served = localized_snippets(tags, language)
    return _join(*(served[t.translation_key].name for t in tags if t.translation_key in served))


def _subject_name(subject: Any, language: str) -> str:
    served = localized_snippet(subject, language)
    return served.name if served else ""


def _course_versions(key: UUID) -> list[Version]:
    source = public_courses().filter(translation_key=key).select_related("subject").first()
    if source is None:
        return []
    tags = [link.tag for link in source.course_tags.select_related("tag")]
    instructors = _join(*(link.instructor.name for link in source.course_instructors.all()))
    out = []
    for language, page in _all(CoursePage, source):
        if language not in LANGUAGES:
            continue
        out.append(
            Version(
                locale=language,
                object_id=page.pk,
                a=page.title,
                b=_join(page.subtitle, page.short_description),
                c=_join(
                    stream_text(page.about),
                    stream_text(page.outcomes),
                    stream_text(page.faq),
                    _subject_name(source.subject, language),
                    _tag_names(tags, language),
                    instructors,
                ),
            )
        )
    return out


def _lesson_versions(key: UUID) -> list[Version]:
    source = public_lessons_by_key([key]).get(key)
    if source is None:
        return []
    course = course_of(source)
    course_key = course.translation_key if course else None
    course_titles: dict[str, str] = {}
    if course is not None:
        course_titles = {lang: p.title for lang, p in reversed(_all(CoursePage, course))}
    transcripts = {t.language: t.text for t in source.transcripts.all()}
    out = []
    for language, page in _all(LessonPage, source):
        if language not in LANGUAGES:
            continue
        out.append(
            Version(
                locale=language,
                object_id=page.pk,
                a=page.title,
                b=course_titles.get(language) or (course.title if course else ""),
                c=_join(stream_text(page.body), page.about_video),
                d=transcripts.get(language, ""),
                course_key=course_key,
            )
        )
    return out


def _question_versions(key: UUID) -> list[Version]:
    source = public_questions().filter(translation_key=key).select_related("subject").first()
    if source is None:
        return []
    tags = [link.tag for link in source.question_tags.select_related("tag")]
    out = []
    for language, page in _all(QuestionPage, source):
        if language not in LANGUAGES:
            continue
        out.append(
            Version(
                locale=language,
                object_id=page.pk,
                a=page.title,
                b=page.question,
                c=_join(
                    stream_text(page.answer),
                    _subject_name(source.subject, language),
                    _tag_names(tags, language),
                ),
            )
        )
    return out


def _path_versions(key: UUID) -> list[Version]:
    source = public_paths().filter(translation_key=key).first()
    if source is None:
        return []
    out = []
    for language, path in _all(LearningPath, source, pages=False):
        if language in LANGUAGES:
            out.append(
                Version(locale=language, object_id=path.pk, a=path.title, b=path.description)
            )
    return out


def _article_versions(key: UUID) -> list[Version]:
    """Each live version in its own language (a one-language article is found in that language
    only, ADR-0016); words from the title, dek, body, category, tags and authors."""
    out = []
    for page in blog_public.versions(key):
        language = page.locale.language_code
        if language not in LANGUAGES:
            continue
        links = page.article_authors.select_related("author")
        authors = blog_public.localized([link.author for link in links], language)
        category = (
            blog_public.localized([page.category], language).get(page.category.translation_key)
            if page.category
            else None
        )
        tags = [link.tag for link in page.article_tags.select_related("tag")]
        out.append(
            Version(
                locale=language,
                object_id=page.pk,
                a=page.title,
                b=page.dek,
                c=_join(
                    stream_text(page.body),
                    category.name if category else "",
                    _tag_names(tags, language),
                    *(a.name for a in authors.values()),
                ),
            )
        )
    return out


_BUILDERS = {
    Kind.COURSE: _course_versions,
    Kind.LESSON: _lesson_versions,
    Kind.QUESTION: _question_versions,
    Kind.PATH: _path_versions,
    Kind.ARTICLE: _article_versions,
}


def versions(kind: str, key: UUID) -> list[Version]:
    """The public language versions of an item; empty when it isn't public (it leaves the index)."""
    return _BUILDERS[Kind(kind)](key)


def public_keys(kind: str) -> list[UUID]:
    """Every public item of a kind (for a rebuild)."""
    if kind == Kind.COURSE:
        return list(public_courses().values_list("translation_key", flat=True))
    if kind == Kind.LESSON:
        candidates = LessonPage.objects.live()  # every language (slice 018d)
        keys = list(candidates.values_list("translation_key", flat=True).distinct())
        public: list[UUID] = []
        for start in range(0, len(keys), 500):
            public.extend(public_lessons_by_key(keys[start : start + 500]))
        return public
    if kind == Kind.QUESTION:
        return list(public_questions().values_list("translation_key", flat=True))
    if kind == Kind.ARTICLE:
        return list(
            blog_public.public_articles().values_list("translation_key", flat=True).distinct()
        )
    return list(public_paths().values_list("translation_key", flat=True))
