"""The blog (specs/018-blog/data-model.md, docs/05-information-architecture.md § Blog).

Pages: BlogIndexPage (one per language, a draft until the Owner publishes it) → ArticlePage.
Articles may exist in one language only (ADR-0016): identity is the page's `translation_key`.
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.http import HttpRequest
from django.utils.http import urlencode
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel
from wagtail.admin.widgets import SlugInput
from wagtail.fields import StreamField
from wagtail.models import Orderable, Page, TranslatableMixin
from wagtail_headless_preview.models import HeadlessPreviewMixin
from wagtail_localize.fields import SynchronizedField

from cms.blocks import ArticleBodyBlock
from cms.models import BasePage
from cms.paths import DEFAULT_LANGUAGE, LANGUAGES
from core.slugs import NameFieldPanel, SnippetSlugForm

from .forms import ArticlePageForm

BLOG_SLUG = "blog"


class BlogCategory(TranslatableMixin, models.Model):
    name = models.CharField(max_length=80)
    slug = models.SlugField(max_length=80, allow_unicode=False)
    description = models.TextField(
        max_length=300, blank=True, help_text="Shown on the category page"
    )
    sort_order = models.PositiveSmallIntegerField(default=100)

    override_translatable_fields = [SynchronizedField("slug"), SynchronizedField("sort_order")]
    base_form_class = SnippetSlugForm
    panels = [
        NameFieldPanel("name"),
        FieldPanel("slug", widget=SlugInput),
        FieldPanel("description"),
        FieldPanel("sort_order"),
    ]

    class Meta(TranslatableMixin.Meta):
        ordering = ["sort_order", "name"]
        verbose_name = "blog category"
        verbose_name_plural = "blog categories"
        constraints = [
            models.UniqueConstraint(fields=["slug", "locale"], name="blog_category_slug_locale")
        ]

    def __str__(self) -> str:
        return self.name


class Author(TranslatableMixin, models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=80, allow_unicode=False)
    photo = models.ForeignKey(
        "wagtailimages.Image", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    bio = models.TextField(max_length=400, blank=True, help_text="A short public bio")
    # optional links; never exposed by the public API (FR-029)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="author_profiles",
        help_text="The staff account that writes as this author: gets comment emails",
    )
    instructor = models.ForeignKey(
        "courses.Instructor", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    override_translatable_fields = [
        SynchronizedField("slug"),
        SynchronizedField("photo"),
        SynchronizedField("user"),
        SynchronizedField("instructor"),
    ]
    base_form_class = SnippetSlugForm
    panels = [
        NameFieldPanel("name"),
        FieldPanel("slug", widget=SlugInput),
        FieldPanel("photo"),
        FieldPanel("bio"),
        MultiFieldPanel([FieldPanel("user"), FieldPanel("instructor")], heading="Links (private)"),
    ]

    class Meta(TranslatableMixin.Meta):
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["slug", "locale"], name="blog_author_slug_locale")
        ]

    def __str__(self) -> str:
        return self.name


class BlogIndexPage(BasePage):
    """The /blog section: optional intro blocks above the featured article and the list."""

    page_description = "The blog of one language (/blog): lists its articles. One per language."

    parent_page_types = ["cms.HomePage"]
    subpage_types = ["blog.ArticlePage"]
    max_count = len(LANGUAGES)  # one per language

    class Meta:
        verbose_name = "Blog"

    def clean(self) -> None:
        super().clean()
        if self.slug != BLOG_SLUG:
            raise ValidationError({"slug": "The blog's slug must be “blog”."})
        others = BlogIndexPage.objects.filter(locale_id=self.locale_id).exclude(pk=self.pk)
        if self.locale_id and others.exists():
            raise ValidationError("There is already a blog in this language.")


class ArticlePage(HeadlessPreviewMixin, Page):
    page_description = "A blog article: cover, text, authors and category."
    # Required to submit or publish; Wagtail defers these on draft saves (FR-024, research R5)
    dek = models.CharField(max_length=240, help_text="One sentence under the title")
    cover = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        on_delete=models.PROTECT,
        related_name="+",
        help_text="Wide image, shown 16:9",
    )
    cover_alt = models.CharField(max_length=200, help_text="Describe the cover for screen readers")
    body = StreamField(ArticleBodyBlock(), blank=True)
    category = models.ForeignKey(
        BlogCategory, null=True, on_delete=models.PROTECT, related_name="+"
    )
    featured = models.BooleanField(default=False, help_text="Show at the top of the blog")
    allow_comments = models.BooleanField(default=True)
    social_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Shown when the article is shared (cropped to 1200 by 630)",
    )
    noindex = models.BooleanField(default=False, verbose_name="Hide from search engines")
    reading_minutes = models.PositiveSmallIntegerField(default=1, editable=False)
    published_at = models.DateTimeField(null=True, blank=True, editable=False, db_index=True)

    override_translatable_fields = [
        SynchronizedField("cover"),
        SynchronizedField("category"),
        SynchronizedField("featured"),
        SynchronizedField("allow_comments"),
        SynchronizedField("social_image"),
        SynchronizedField("noindex"),
    ]

    parent_page_types = ["blog.BlogIndexPage"]
    subpage_types: list[str] = []
    base_form_class = ArticlePageForm

    content_panels = [
        *Page.content_panels,
        FieldPanel("start_from"),  # form-only, on create (forms.ArticlePageForm)
        FieldPanel("dek"),
        MultiFieldPanel([FieldPanel("cover"), FieldPanel("cover_alt")], heading="Cover"),
        FieldPanel("body"),
        MultiFieldPanel(
            [
                FieldPanel("category"),
                InlinePanel("article_authors", label="Authors", min_num=1),
                InlinePanel("article_tags", label="Tags"),
                FieldPanel("featured", permission="blog.feature_article"),
                FieldPanel("allow_comments"),
            ],
            heading="Article",
        ),
    ]
    promote_panels = [
        *Page.promote_panels,
        MultiFieldPanel(
            [FieldPanel("social_image"), FieldPanel("noindex")], heading="Sharing & indexing"
        ),
    ]

    class Meta:
        verbose_name = "Article"
        permissions = [("feature_article", "Can feature articles")]
        indexes = [
            models.Index(fields=["-published_at", "-page_ptr"], name="blog_article_order"),
        ]

    def get_preview_url(self, request: HttpRequest, token: str) -> str:
        language = self.locale.language_code if self.locale_id else DEFAULT_LANGUAGE
        prefix = "" if language == DEFAULT_LANGUAGE else f"/{language}"
        query = urlencode({"content_type": self.get_content_type_str(), "token": token})
        return f"{prefix}/cms-preview?{query}"


class ArticleAuthor(Orderable):
    page = ParentalKey(ArticlePage, on_delete=models.CASCADE, related_name="article_authors")
    author = models.ForeignKey(Author, on_delete=models.PROTECT, related_name="+")

    panels = [FieldPanel("author")]


class ArticleTag(Orderable):
    page = ParentalKey(ArticlePage, on_delete=models.CASCADE, related_name="article_tags")
    tag = models.ForeignKey("courses.Tag", on_delete=models.CASCADE, related_name="+")

    panels = [FieldPanel("tag")]

    class Meta(Orderable.Meta):
        constraints = [
            models.UniqueConstraint(fields=["page", "tag"], name="blog_articletag_unique")
        ]
