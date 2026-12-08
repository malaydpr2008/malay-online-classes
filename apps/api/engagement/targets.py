"""What can be liked and discussed (research R3). Clients say `(kind, key)`; rows point at the
item's anchor, its first-created version (`core.languages.anchors`, slice 018d): the English page
for content made before 018d, the Hindi page for an item written in Hindi first, also once an
English version arrives. `Target.page` is the version that is public (its address, comment switch).
Slice 007 added `question` (007 research R11); slice 018 added `article`, whose rows point at the
article's original version (ADR-0016)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.contrib.contenttypes.models import ContentType

from blog.models import ArticlePage
from blog.paths import article_path
from blog.public import original as original_article
from core.languages import anchor_of
from courses.models import CoursePage, LessonPage, course_of
from courses.paths import course_path, is_masterclass, lesson_path
from courses.public import public_courses, public_lessons_by_key
from qa.models import QuestionPage
from qa.public import public_questions, question_path

COURSE = "course"
LESSON = "lesson"
QUESTION = "question"
ARTICLE = "article"
KINDS = (COURSE, LESSON, QUESTION, ARTICLE)


@dataclass(frozen=True)
class Target:
    kind: str
    page: Any
    content_type_id: int
    anchor: int = 0  # the rows' object id; 0 means the page itself (articles)

    @property
    def object_id(self) -> int:
        return self.anchor or int(self.page.pk)

    @property
    def filter(self) -> dict[str, Any]:
        return {"content_type_id": self.content_type_id, "object_id": self.object_id}

    @property
    def comments_open(self) -> bool:
        return bool(self.page.allow_comments)

    @property
    def course(self) -> Any:
        """The course whose instructors moderate and get emails; none for Questions, articles."""
        if self.kind in (QUESTION, ARTICLE):
            return None
        return self.page if self.kind == COURSE else course_of(self.page)

    @property
    def path(self) -> str:
        if self.kind == QUESTION:
            return question_path(self.page)
        if self.kind == ARTICLE:
            return article_path(self.page)
        return course_path(self.page) if self.kind == COURSE else lesson_path(self.page)


def _content_type(model: Any) -> int:
    return int(ContentType.objects.get_for_model(model).pk)


def resolve(kind: str, key: UUID) -> Target | None:
    """The public content a client names, or None (unknown, unpublished, or a masterclass's lesson:
    a masterclass uses its course as its target, so a card counts its likes)."""
    if kind == COURSE:
        course = public_courses().filter(translation_key=key).first()
        if course is None:
            return None
        return Target(COURSE, course, _content_type(CoursePage), anchor_of(course))
    if kind == LESSON:
        lesson = public_lessons_by_key([key]).get(key)
        if lesson is None:
            return None
        course = course_of(lesson)
        if course is None or is_masterclass(course):
            return None
        return Target(LESSON, lesson, _content_type(LessonPage), anchor_of(lesson))
    if kind == QUESTION:
        question = public_questions().filter(translation_key=key).first()
        if question is None:
            return None
        return Target(QUESTION, question, _content_type(QuestionPage), anchor_of(question))
    if kind == ARTICLE:
        article = original_article(key)
        return Target(ARTICLE, article, _content_type(ArticlePage)) if article else None
    return None


def of_comment(comment: Any) -> Target | None:
    """The public content a comment belongs to, or None if it isn't public now."""
    model = ContentType.objects.get_for_id(comment.content_type_id).model_class()
    if model is CoursePage:
        kind = COURSE
    elif model is LessonPage:
        kind = LESSON
    elif model is QuestionPage:
        kind = QUESTION
    elif model is ArticlePage:
        kind = ARTICLE
    else:
        return None
    page = model.objects.filter(pk=comment.object_id).first()
    return resolve(kind, page.translation_key) if page is not None else None


def page_of(comment: Any) -> Any:
    """The comment's page, public or not: moderators need the context either way."""
    model: Any = ContentType.objects.get_for_id(comment.content_type_id).model_class()
    return model.objects.filter(pk=comment.object_id).first() if model else None
