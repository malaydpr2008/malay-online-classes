"""Course structure (specs/003-course-catalog/data-model.md, docs/02-course-structure.md § 1-3).

Pages: CoursesIndexPage → CoursePage → ChapterPage → LessonPage. Taxonomy and learning paths are
translatable snippets. Structure (subject, tags, instructors, related courses, resources, order) is
synchronised across translations (research R3): wagtail-localize copies child relations and the
overridden fields below, and the API localises the referenced snippets through `translation_key`.
"""

from __future__ import annotations

import math
import secrets
from pathlib import PurePath
from typing import Any

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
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
from wagtail.admin.widgets import SlugInput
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
from core.slugs import (
    NameFieldPanel,
    SlugFromTitleMixin,
    SnippetSlugForm,
    TitledSnippetSlugForm,
    ascii_slug_error,
)
from videos import markers as marker_text
from videos.vtt import VttError, parse_transcript, parse_vtt
from ytsync.panels import SyncedLessonPanel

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
    VIDEO = "video", "Video"


# Percent at which a lesson completes by itself; resource lessons by Mark complete (005 FR-007).
AUTO_COMPLETE_AT: dict[str, int | None] = {
    LessonKind.ARTICLE: 95,
    LessonKind.RESOURCE: None,
    LessonKind.VIDEO: 90,
}

# Lesson kinds editors can pick (003 FR-007; video since slice 004 FR-013).
AUTHORABLE_KINDS = (LessonKind.ARTICLE, LessonKind.RESOURCE, LessonKind.VIDEO)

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

    base_form_class = SnippetSlugForm
    panels = [
        NameFieldPanel("name"),
        FieldPanel("slug", widget=SlugInput),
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
    base_form_class = SnippetSlugForm
    panels = [NameFieldPanel("name"), FieldPanel("slug", widget=SlugInput)]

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

    page_description = "The courses section (/courses): the catalog. One per language."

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


class CoursePageForm(SlugFromTitleMixin, WagtailAdminPageForm):
    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        error = ascii_slug_error(cleaned.get("slug") or "")
        if error:
            self.add_error("slug", error)
        return cleaned


class CoursePage(CoursePageBase):
    page_description = "A course or a masterclass: its landing page, holding chapters."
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
    trailer = models.ForeignKey(
        "videos.VideoAsset",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        help_text="Optional: shown as “Watch trailer” on the course page (slice 004)",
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
    # learners who have started this course: orders the catalog, never served (005 research R11)
    learners_started = models.PositiveIntegerField(default=0, editable=False)
    allow_comments = models.BooleanField(default=True)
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
        MultiFieldPanel(
            [FieldPanel("cover"), FieldPanel("cover_alt"), FieldPanel("trailer")], heading="Cover"
        ),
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
            ObjectList([*Page.settings_panels, FieldPanel("allow_comments")], heading="Settings"),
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


class ChapterPageForm(SlugFromTitleMixin, WagtailAdminPageForm):
    pass


class ChapterPage(CoursePageBase):
    page_description = (
        "A chapter of a course: groups lessons (it has no page of its own on the website)."
    )
    summary = models.TextField(max_length=300, blank=True)
    is_preview_free = models.BooleanField(
        default=False, help_text="Reserved for a future paid tier; ignored for now"
    )

    parent_page_types = ["courses.CoursePage"]
    subpage_types = ["courses.LessonPage"]
    base_form_class = ChapterPageForm
    content_panels = [*Page.content_panels, FieldPanel("summary")]
    settings_panels = [*Page.settings_panels, FieldPanel("is_preview_free")]

    class Meta:
        verbose_name = "Chapter"

    def clean(self) -> None:
        super().clean()
        course = self.get_parent().specific if self.path and self.depth else None
        if isinstance(course, CoursePage) and course.format == Format.MASTERCLASS:
            others = ChapterPage.objects.child_of(course).exclude(pk=self.pk)
            if others.exists():
                raise ValidationError(
                    "A masterclass has exactly one chapter, with one video lesson."
                )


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


def video_seconds(video: Any) -> float:
    return float(video.duration_seconds or 0) if video is not None else 0.0


def unready_reason(video: Any) -> str:
    if video.status in ("uploaded", "processing"):
        return "still processing"
    return "failed to process" if video.status == "failed" else "not playable"


class LessonPageForm(SlugFromTitleMixin, WagtailAdminPageForm):
    markers_paste = forms.CharField(
        label="Paste markers",
        required=False,
        widget=forms.Textarea(attrs={"rows": 6, "placeholder": "00:00 Introduction"}),
        help_text="One “time label” per line, e.g. a YouTube chapter list. Replaces the markers.",
    )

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
        from ytsync.services import is_synced  # 007a: YouTube owns these fields while synced

        if self.instance.pk and is_synced(self.instance.pk):
            for name in ("title", "about_video"):
                if name in self.fields:
                    self.fields[name].disabled = True
                    self.fields[name].help_text = "Managed by YouTube; edit it on YouTube."

    def slug_is_free(self, slug: str) -> bool:
        """Lesson URLs skip the chapter: free in the whole course (FR-011)."""
        chapter = self.parent_page if self.instance.pk is None else self.instance.get_parent()
        return lesson_slug_error(slug, chapter, self.instance.pk) is None

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        chapter = self.parent_page if self.instance.pk is None else self.instance.get_parent()
        error = lesson_slug_error(cleaned.get("slug") or "", chapter, self.instance.pk)
        if error:
            self.add_error("slug", error)
        video = cleaned.get("video")
        pasted = (cleaned.get("markers_paste") or "").strip()
        if pasted:
            parsed, problems = marker_text.parse(pasted, video.duration_seconds if video else None)
            for problem in problems:
                self.add_error("markers_paste", problem)
            if not problems:
                cleaned["markers"] = self.fields["markers"].block.to_python(
                    [{"type": "marker", "value": m} for m in parsed]
                )
        publishing = "action-publish" in self.data
        if (
            cleaned.get("kind") == LessonKind.VIDEO
            and video
            and publishing
            and not video.is_playable
        ):
            # FR-016; the public rule also hides such lessons (workflows, scheduled publishing)
            self.add_error("video", f"This video is {unready_reason(video)}; publish later.")
        return cleaned


class MarkerBlock(blocks.StructBlock):
    """(time, label): times are synchronised across languages, labels translated (004 R10)."""

    time = blocks.IntegerBlock(min_value=0, help_text="Seconds from the start")
    label = blocks.CharBlock(max_length=120)

    class Meta:
        icon = "time"
        label = "Marker"


class LessonPage(CoursePageBase):
    page_description = "One lesson of a chapter: video, article or downloads."
    kind = models.CharField(max_length=10, choices=LessonKind.choices, default=LessonKind.ARTICLE)
    video = models.ForeignKey(
        "videos.VideoAsset",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        help_text="Video lessons: pick from the video library (upload there first)",
    )
    markers = StreamField([("marker", MarkerBlock())], blank=True)
    body = StreamField(LessonBodyBlock(), blank=True)
    duration_minutes = models.PositiveSmallIntegerField(
        default=5,
        help_text="Resource lessons only; article reading time is calculated automatically",
    )
    allow_comments = models.BooleanField(default=True)
    about_video = models.TextField(
        blank=True,
        default="",
        verbose_name="About this video",
        help_text="Plain text shown above the notes; links become clickable",
    )  # YouTube's description for synced lessons (007a R12)

    parent_page_types = ["courses.ChapterPage"]
    subpage_types: list[str] = []
    base_form_class = LessonPageForm
    content_panels = [
        SyncedLessonPanel(),
        *Page.content_panels,
        FieldPanel("kind"),
        MultiFieldPanel(
            [
                FieldPanel("video"),
                FieldPanel("markers_paste"),
                FieldPanel("markers"),
                InlinePanel("captions", label="Captions (WebVTT)", max_num=2),
                InlinePanel("transcripts", label="Transcripts (WebVTT or .txt)", max_num=2),
            ],
            heading="Video",
        ),
        FieldPanel("about_video"),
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
            errors["kind"] = "A masterclass has exactly one lesson, and it is a video lesson."
        if (
            isinstance(course, CoursePage)
            and course.format == Format.MASTERCLASS
            and LessonPage.objects.descendant_of(course).exclude(pk=self.pk).exists()
        ):
            errors["title"] = "A masterclass has exactly one lesson: edit the existing one."
        if self.kind == LessonKind.VIDEO and not self.video_id:
            errors["video"] = "Choose the video for this lesson."
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> Any:
        language = self.locale.language_code if self.locale_id else DEFAULT_LANGUAGE
        if self.kind == LessonKind.ARTICLE:
            self.duration_minutes = reading_time.minutes(
                reading_time.stream_text(self.body), language
            )
        elif self.kind == LessonKind.VIDEO and (seconds := video_seconds(self.video)):
            self.duration_minutes = max(1, math.ceil(seconds / 60))
        return super().save(*args, **kwargs)

    @property
    def marker_list(self) -> list[dict[str, Any]]:
        return [{"time": int(b.value["time"]), "label": b.value["label"]} for b in self.markers]


class LessonResource(Orderable):
    page = ParentalKey(LessonPage, on_delete=models.CASCADE, related_name="lesson_resources")
    document = models.ForeignKey("wagtaildocs.Document", on_delete=models.CASCADE, related_name="+")

    panels = [FieldPanel("document")]


class TrackLanguage(models.TextChoices):
    EN = "en", "English"
    HI = "hi", "Hindi"


def track_path(instance: Any, filename: str) -> str:
    """Unguessable public path (004 research R5): /media/captions/{token}.vtt or .txt."""
    suffix = PurePath(filename).suffix.lower() or ".vtt"
    return f"captions/{secrets.token_urlsafe(16)}{suffix}"


class LessonTrack(Orderable):
    """Captions and transcripts: one validated, normalised file per language (004 R11)."""

    language = models.CharField(max_length=2, choices=TrackLanguage.choices)
    file = models.FileField(upload_to=track_path, max_length=200)

    panels = [FieldPanel("language"), FieldPanel("file")]

    class Meta(Orderable.Meta):
        abstract = True

    def new_upload(self) -> tuple[bytes, str] | None:
        """The bytes and name of a newly uploaded file, or None when the file is unchanged."""
        if not self.file or getattr(self.file, "_committed", True):
            return None
        self.file.open("rb")
        data = self.file.read()
        self.file.seek(0)
        return data, PurePath(self.file.name or "").name

    def replace_file(self, text: str, suffix: str) -> None:
        self.file.save(f"track{suffix}", ContentFile(text.encode("utf-8")), save=False)


class LessonCaption(LessonTrack):
    page = ParentalKey(LessonPage, on_delete=models.CASCADE, related_name="captions")

    class Meta(LessonTrack.Meta):
        constraints = [
            models.UniqueConstraint(fields=["page", "language"], name="caption_one_per_language")
        ]

    def clean(self) -> None:
        super().clean()
        upload = self.new_upload()
        if upload is None:
            return
        data, name = upload
        if not name.lower().endswith(".vtt"):
            raise ValidationError({"file": "Captions must be a WebVTT (.vtt) file."})
        try:
            text, _ = parse_vtt(data)
        except VttError as exc:
            raise ValidationError({"file": str(exc)}) from exc
        self.replace_file(text, ".vtt")


class TranscriptKind(models.TextChoices):
    TIMED = "timed", "Timed (WebVTT)"
    PLAIN = "plain", "Plain text"


class LessonTranscript(LessonTrack):
    page = ParentalKey(LessonPage, on_delete=models.CASCADE, related_name="transcripts")
    kind = models.CharField(
        max_length=5, choices=TranscriptKind.choices, default=TranscriptKind.TIMED, editable=False
    )
    cues = models.JSONField(default=list, editable=False)
    text = models.TextField(blank=True, editable=False)  # kept for search (slice 010)

    class Meta(LessonTrack.Meta):
        constraints = [
            models.UniqueConstraint(fields=["page", "language"], name="transcript_one_per_language")
        ]

    def clean(self) -> None:
        super().clean()
        upload = self.new_upload()
        if upload is None:
            return
        data, name = upload
        if not name.lower().endswith((".vtt", ".txt")):
            raise ValidationError({"file": "Transcripts must be WebVTT (.vtt) or text (.txt)."})
        try:
            parsed = parse_transcript(data, name)
        except VttError as exc:
            raise ValidationError({"file": str(exc)}) from exc
        self.kind = parsed["kind"]
        self.cues = parsed["cues"]
        self.text = parsed["text"] or " ".join(cue["text"] for cue in parsed["cues"])
        self.replace_file(parsed["normalised"], ".vtt" if parsed["kind"] == "timed" else ".txt")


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

    base_form_class = TitledSnippetSlugForm
    panels = [
        NameFieldPanel("title"),
        FieldPanel("slug", widget=SlugInput),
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
    "LessonCaption",
    "LessonKind",
    "LessonPage",
    "LessonResource",
    "LessonTranscript",
    "Level",
    "MarkerBlock",
    "PathItem",
    "RelatedCourse",
    "Subject",
    "Tag",
    "course_of",
]
