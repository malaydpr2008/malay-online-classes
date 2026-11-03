"""Course structure (specs/003-course-catalog/data-model.md, docs/02-course-structure.md § 1-3).

Pages: CoursesIndexPage → CoursePage → ChapterPage → LessonPage. Taxonomy and learning paths are
translatable snippets. Structure (subject, tags, instructors, related courses, resources, order) is
synchronised across translations (research R3): wagtail-localize copies child relations and the
overridden fields below, and the API localises the referenced snippets through `translation_key`.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.http import HttpRequest
from django.utils.http import urlencode
from modelcluster.fields import ParentalKey
from modelcluster.models import ClusterableModel
from wagtail import blocks
from wagtail.admin.forms import WagtailAdminPageForm
from wagtail.admin.panels import (
    FieldPanel,
    InlinePanel,
    MultiFieldPanel,
    ObjectList,
    TabbedInterface,
)
from wagtail.fields import StreamField
from wagtail.models import (
    DraftStateMixin,
    Orderable,
    Page,
    RevisionMixin,
    TranslatableMixin,
)
from wagtail_headless_preview.models import HeadlessPreviewMixin
from wagtail_localize.fields import SynchronizedField

from cms.blocks import CourseAboutBlock, LessonBodyBlock, PageBodyBlock
from cms.blocks.faq import FaqItemBlock
from cms.paths import DEFAULT_LANGUAGE, RESERVED_SLUGS

from . import reading_time


class Format(models.TextChoices):
    SERIES = "series", "Series"
    MASTERCLASS = "masterclass", "Masterclass"
    TEXT = "text", "Text course"


class Level(models.TextChoices):
    BEGINNER = "beginner", "Beginner"
    INTERMEDIATE = "intermediate", "Intermediate"
    ADVANCED = "advanced", "Advanced"
    ALL = "all", "All levels"


class ContentLanguage(models.TextChoices):
    EN = "en", "English"
    HI = "hi", "Hindi"
    BILINGUAL = "bilingual", "Bilingual"


class LessonKind(models.TextChoices):
    ARTICLE = "article", "Article"
    RESOURCE = "resource", "Resource"
    VIDEO = "video", "Video (slice 004)"


# Lesson kinds editors can pick in this slice (FR-007); video arrives with the video pipeline.
AUTHORABLE_KINDS = (LessonKind.ARTICLE, LessonKind.RESOURCE)

COLOURS = [
    ("navy", "Navy"),
    ("saffron", "Saffron"),
    ("emerald", "Emerald"),
    ("sky", "Sky"),
    ("rose", "Rose"),
    ("violet", "Violet"),
]
ICONS = [
    ("book", "Book"),
    ("calculator", "Calculator"),
    ("atom", "Atom"),
    ("flask", "Flask"),
    ("code", "Code"),
    ("languages", "Languages"),
    ("globe", "Globe"),
    ("palette", "Palette"),
]


def ascii_slug_error(slug: str) -> str | None:
    """FR-012: slugs are ASCII (Hindi titles get a transliterated English slug)."""
    if slug and not slug.isascii():
        return "Use English letters, digits and hyphens only (transliterate Hindi titles)."
    return None


def reserved_error(slug: str) -> str | None:
    if slug.lower() in RESERVED_SLUGS:
        return f"“{slug}” is reserved for a section of the website. Choose another slug."
    return None


# ── Taxonomy snippets ──────────────────────────────────────────────────────────────────────


class Subject(TranslatableMixin, models.Model):
    name = models.CharField(max_length=80)
    slug = models.SlugField(max_length=80, allow_unicode=False)
    short_description = models.CharField(max_length=200, blank=True)
    colour = models.CharField(max_length=20, choices=COLOURS, default="navy")
    icon = models.CharField(max_length=20, choices=ICONS, default="book")
    intro = StreamField(PageBodyBlock(), blank=True, help_text="Shown on the subject page")
    sort_order = models.PositiveSmallIntegerField(default=100)
    is_archived = models.BooleanField(default=False, help_text="Hidden from the catalog")

    override_translatable_fields = [SynchronizedField("slug")]

    panels = [
        FieldPanel("name"),
        FieldPanel("slug"),
        FieldPanel("short_description"),
        MultiFieldPanel([FieldPanel("colour"), FieldPanel("icon")], heading="Look"),
        FieldPanel("intro"),
        MultiFieldPanel([FieldPanel("sort_order"), FieldPanel("is_archived")], heading="Listing"),
    ]

    class Meta(TranslatableMixin.Meta):
        ordering = ["sort_order", "name"]
        constraints = [
            models.UniqueConstraint(fields=["slug", "locale"], name="courses_subject_slug_locale")
        ]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        error = reserved_error(self.slug or "")
        if error:
            raise ValidationError({"slug": error})


class Tag(TranslatableMixin, models.Model):
    name = models.CharField(max_length=60)
    slug = models.SlugField(max_length=60, allow_unicode=False)

    override_translatable_fields = [SynchronizedField("slug")]
    panels = [FieldPanel("name"), FieldPanel("slug")]

    class Meta(TranslatableMixin.Meta):
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["slug", "locale"], name="courses_tag_slug_locale")
        ]

    def __str__(self) -> str:
        return self.name


class Instructor(TranslatableMixin, models.Model):
    name = models.CharField(max_length=80)
    title = models.CharField(max_length=120, blank=True, help_text="e.g. Maths teacher, 12 years")
    photo = models.ForeignKey(
        "wagtailimages.Image", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    bio = models.TextField(max_length=600, blank=True)
    # optional link to a staff account; never exposed by the public API (clarification 2)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="instructor_profiles",
    )
    sort_order = models.PositiveSmallIntegerField(default=100)

    override_translatable_fields = [SynchronizedField("name"), SynchronizedField("user")]
    panels = [
        FieldPanel("name"),
        FieldPanel("title"),
        FieldPanel("photo"),
        FieldPanel("bio"),
        FieldPanel("user"),
        FieldPanel("sort_order"),
    ]

    class Meta(TranslatableMixin.Meta):
        ordering = ["sort_order", "name"]

    def __str__(self) -> str:
        return self.name


# ── Pages ──────────────────────────────────────────────────────────────────────────────────


class CoursePageBase(HeadlessPreviewMixin, Page):
    """Preview through the website, like the CMS pages (002 research R6)."""

    class Meta:
        abstract = True

    def get_preview_url(self, request: HttpRequest, token: str) -> str:
        language = self.locale.language_code if self.locale_id else DEFAULT_LANGUAGE
        prefix = "" if language == DEFAULT_LANGUAGE else f"/{language}"
        query = urlencode({"content_type": self.get_content_type_str(), "token": token})
        return f"{prefix}/cms-preview?{query}"


class CoursesIndexPage(CoursePageBase):
    """The single parent of every course; it *is* the /courses route (research R2)."""

    intro = StreamField(PageBodyBlock(), blank=True, help_text="Optional blocks above the catalog")

    parent_page_types = ["cms.HomePage"]
    subpage_types = ["courses.CoursePage"]
    max_count = 2  # one per language
    content_panels = [*Page.content_panels, FieldPanel("intro")]

    class Meta:
        verbose_name = "Courses section"

    def clean(self) -> None:
        super().clean()
        if self.slug != "courses":
            raise ValidationError({"slug": "The courses section's slug must be “courses”."})


class CoursePageForm(WagtailAdminPageForm):
    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        error = ascii_slug_error(cleaned.get("slug") or "")
        if error:
            self.add_error("slug", error)
        return cleaned


class CoursePage(CoursePageBase):
    subtitle = models.CharField(max_length=160, blank=True)
    format = models.CharField(max_length=12, choices=Format.choices, default=Format.SERIES)
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="+")
    level = models.CharField(max_length=12, choices=Level.choices, default=Level.ALL)
    content_language = models.CharField(
        max_length=10,
        choices=ContentLanguage.choices,
        default=ContentLanguage.EN,
        help_text="The language spoken or written in the lessons (not the website language)",
    )
    cover = models.ForeignKey(
        "wagtailimages.Image",
        on_delete=models.PROTECT,
        related_name="+",
        help_text="16:9, at least 1600 by 900 pixels",
    )
    cover_alt = models.CharField(max_length=200, help_text="Describe the cover for screen readers")
    short_description = models.CharField(
        max_length=160, help_text="Used on cards, in search results and when shared (≤ 160)"
    )
    about = StreamField(CourseAboutBlock(), blank=True)
    outcomes = StreamField(
        [("outcome", blocks.CharBlock(max_length=160))],
        blank=True,
        help_text="What you'll learn: 4 to 8 points",
    )
    prerequisites = StreamField([("item", blocks.CharBlock(max_length=200))], blank=True)
    audience = StreamField([("item", blocks.CharBlock(max_length=200))], blank=True)
    faq = StreamField([("item", FaqItemBlock())], blank=True)
    featured = models.BooleanField(default=False)
    sort_priority = models.PositiveSmallIntegerField(
        default=100, help_text="Lower comes first in “Recommended”"
    )
    # denormalised on publish (research R4); per locale
    lesson_count = models.PositiveSmallIntegerField(default=0, editable=False)
    total_minutes = models.PositiveIntegerField(default=0, editable=False)
    content_updated_at = models.DateTimeField(null=True, blank=True, editable=False)

    override_translatable_fields = [SynchronizedField("subject"), SynchronizedField("cover")]

    parent_page_types = ["courses.CoursesIndexPage"]
    subpage_types = ["courses.ChapterPage"]
    base_form_class = CoursePageForm

    content_panels = [
        *Page.content_panels,
        FieldPanel("subtitle"),
        MultiFieldPanel(
            [
                FieldPanel("format"),
                FieldPanel("subject"),
                InlinePanel("course_tags", label="Tags"),
                FieldPanel("level"),
                FieldPanel("content_language"),
            ],
            heading="Classification",
        ),
        MultiFieldPanel([FieldPanel("cover"), FieldPanel("cover_alt")], heading="Cover"),
        FieldPanel("short_description"),
        FieldPanel("outcomes"),
        FieldPanel("about"),
        FieldPanel("prerequisites"),
        FieldPanel("audience"),
        InlinePanel("course_instructors", label="Instructors"),
        FieldPanel("faq"),
        InlinePanel("course_resources", label="Course downloads"),
    ]
    promotion_panels = [
        FieldPanel("featured"),
        FieldPanel("sort_priority"),
        InlinePanel("related_courses", label="Related courses", max_num=6),
    ]
    edit_handler = TabbedInterface(
        [
            ObjectList(content_panels, heading="Content"),
            ObjectList(promotion_panels, heading="Promotion"),
            ObjectList(Page.promote_panels, heading="SEO"),
            ObjectList(Page.settings_panels, heading="Settings"),
        ]
    )

    class Meta:
        verbose_name = "Course"
        indexes = [
            models.Index(fields=["format"]),
            models.Index(fields=["level"]),
            models.Index(fields=["content_language"]),
            models.Index(fields=["featured", "sort_priority"]),
            models.Index(fields=["total_minutes"]),
        ]

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        count = len(self.outcomes or [])
        if not 4 <= count <= 8:
            errors["outcomes"] = "Add 4 to 8 outcomes (“What you'll learn”)."
        if self.cover_id and not (self.cover_alt or "").strip():
            errors["cover_alt"] = "Describe the cover for screen readers."
        if error := ascii_slug_error(self.slug or ""):
            errors["slug"] = error
        if errors:
            raise ValidationError(errors)


class CourseTag(Orderable):
    page = ParentalKey(CoursePage, on_delete=models.CASCADE, related_name="course_tags")
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, related_name="+")

    panels = [FieldPanel("tag")]


class CourseInstructor(Orderable):
    page = ParentalKey(CoursePage, on_delete=models.CASCADE, related_name="course_instructors")
    instructor = models.ForeignKey(Instructor, on_delete=models.CASCADE, related_name="+")

    panels = [FieldPanel("instructor")]


class CourseResource(Orderable):
    page = ParentalKey(CoursePage, on_delete=models.CASCADE, related_name="course_resources")
    document = models.ForeignKey("wagtaildocs.Document", on_delete=models.CASCADE, related_name="+")

    panels = [FieldPanel("document")]


class RelatedCourse(Orderable):
    page = ParentalKey(CoursePage, on_delete=models.CASCADE, related_name="related_courses")
    course = models.ForeignKey(CoursePage, on_delete=models.CASCADE, related_name="+")

    panels = [FieldPanel("course", heading="Course")]


class ChapterPage(CoursePageBase):
    summary = models.TextField(max_length=300, blank=True)
    is_preview_free = models.BooleanField(
        default=False, help_text="Reserved for a future paid tier; ignored for now"
    )

    parent_page_types = ["courses.CoursePage"]
    subpage_types = ["courses.LessonPage"]
    content_panels = [*Page.content_panels, FieldPanel("summary")]
    settings_panels = [*Page.settings_panels, FieldPanel("is_preview_free")]

    class Meta:
        verbose_name = "Chapter"


def course_of(page: Page) -> Page | None:
    """The CoursePage above a lesson or chapter (specific), or None."""
    return CoursePage.objects.filter(
        path__in=[page.path[: i * Page.steplen] for i in range(1, page.depth)]
    ).first()


def lesson_slug_error(slug: str, chapter: Page | None, exclude_pk: int | None) -> str | None:
    """FR-011: lesson URLs skip the chapter, so slugs are unique within the whole course."""
    if chapter is None or not slug:
        return None
    course = chapter.get_parent()
    others = (
        LessonPage.objects.descendant_of(course)
        .filter(slug=slug, locale_id=chapter.locale_id)
        .exclude(pk=exclude_pk)
    )
    if others.exists():
        return "Another lesson in this course already uses this slug."
    return ascii_slug_error(slug)


class LessonPageForm(WagtailAdminPageForm):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if "kind" in self.fields:
            allowed = {str(kind) for kind in AUTHORABLE_KINDS}
            current = getattr(self.instance, "kind", "")
            self.fields["kind"].choices = [
                choice
                for choice in self.fields["kind"].choices
                if choice[0] in allowed or choice[0] == current
            ]

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        chapter = self.parent_page if self.instance.pk is None else self.instance.get_parent()
        error = lesson_slug_error(cleaned.get("slug") or "", chapter, self.instance.pk)
        if error:
            self.add_error("slug", error)
        return cleaned


class LessonPage(CoursePageBase):
    kind = models.CharField(max_length=10, choices=LessonKind.choices, default=LessonKind.ARTICLE)
    body = StreamField(LessonBodyBlock(), blank=True)
    duration_minutes = models.PositiveSmallIntegerField(
        default=5,
        help_text="Resource lessons only; article reading time is calculated automatically",
    )
    allow_comments = models.BooleanField(default=True)

    parent_page_types = ["courses.ChapterPage"]
    subpage_types: list[str] = []
    base_form_class = LessonPageForm
    content_panels = [
        *Page.content_panels,
        FieldPanel("kind"),
        FieldPanel("body"),
        InlinePanel("lesson_resources", label="Downloads"),
        FieldPanel("duration_minutes"),
    ]
    settings_panels = [*Page.settings_panels, FieldPanel("allow_comments")]

    class Meta:
        verbose_name = "Lesson"

    def clean(self) -> None:
        super().clean()
        chapter = self.get_parent() if self.path and self.depth else None
        errors: dict[str, str] = {}
        if error := lesson_slug_error(self.slug or "", chapter, self.pk):
            errors["slug"] = error
        course = chapter.get_parent().specific if chapter is not None else None
        if (
            isinstance(course, CoursePage)
            and course.format == Format.MASTERCLASS
            and self.kind != LessonKind.VIDEO
        ):
            errors["kind"] = "Masterclass lessons are videos; video lessons arrive with slice 004."
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> Any:
        language = self.locale.language_code if self.locale_id else DEFAULT_LANGUAGE
        if self.kind == LessonKind.ARTICLE:
            self.duration_minutes = reading_time.minutes(
                reading_time.stream_text(self.body), language
            )
        return super().save(*args, **kwargs)


class LessonResource(Orderable):
    page = ParentalKey(LessonPage, on_delete=models.CASCADE, related_name="lesson_resources")
    document = models.ForeignKey("wagtaildocs.Document", on_delete=models.CASCADE, related_name="+")

    panels = [FieldPanel("document")]


# ── Learning paths ─────────────────────────────────────────────────────────────────────────


class LearningPath(
    TranslatableMixin,
    DraftStateMixin,
    RevisionMixin,
    ClusterableModel,
):
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=80, allow_unicode=False)
    description = models.TextField(max_length=600, blank=True)
    cover = models.ForeignKey(
        "wagtailimages.Image", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    cover_alt = models.CharField(max_length=200, blank=True)
    level = models.CharField(max_length=12, choices=Level.choices, default=Level.ALL)
    featured = models.BooleanField(default=False)
    sort_priority = models.PositiveSmallIntegerField(default=100)

    override_translatable_fields = [SynchronizedField("slug"), SynchronizedField("cover")]

    panels = [
        FieldPanel("title"),
        FieldPanel("slug"),
        FieldPanel("description"),
        MultiFieldPanel([FieldPanel("cover"), FieldPanel("cover_alt")], heading="Cover"),
        FieldPanel("level"),
        InlinePanel("items", label="Courses, in order", min_num=1),
        MultiFieldPanel([FieldPanel("featured"), FieldPanel("sort_priority")], heading="Listing"),
    ]

    class Meta(TranslatableMixin.Meta):
        verbose_name = "Learning path"
        ordering = ["-featured", "sort_priority", "title"]
        constraints = [
            models.UniqueConstraint(fields=["slug", "locale"], name="courses_path_slug_locale")
        ]

    def __str__(self) -> str:
        return self.title

    def clean(self) -> None:
        super().clean()
        if error := reserved_error(self.slug or ""):
            raise ValidationError({"slug": error})
        if self.cover_id and not (self.cover_alt or "").strip():
            raise ValidationError({"cover_alt": "Describe the cover for screen readers."})


class PathItem(TranslatableMixin, Orderable):
    """Translatable so the note can be translated; the course link is synchronised."""

    path = ParentalKey(LearningPath, on_delete=models.CASCADE, related_name="items")
    course = models.ForeignKey(CoursePage, on_delete=models.CASCADE, related_name="+")
    note = models.CharField(max_length=200, blank=True, help_text="e.g. “Do this after …”")

    panels = [FieldPanel("course"), FieldPanel("note")]

    class Meta(TranslatableMixin.Meta, Orderable.Meta):
        pass


__all__ = [
    "AUTHORABLE_KINDS",
    "ChapterPage",
    "ContentLanguage",
    "CourseInstructor",
    "CoursePage",
    "CourseResource",
    "CourseTag",
    "CoursesIndexPage",
    "Format",
    "Instructor",
    "LearningPath",
    "LessonKind",
    "LessonPage",
    "LessonResource",
    "Level",
    "PathItem",
    "RelatedCourse",
    "Subject",
    "Tag",
    "course_of",
]
