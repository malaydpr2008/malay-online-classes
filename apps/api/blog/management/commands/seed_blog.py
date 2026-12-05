"""Demo blog for slice 018 (quickstart.md, E2E, Lighthouse). Development and CI only. Idempotent.

Publishes both blogs, adds 6 categories and 4 authors (en + hi; one linked to a Writer account,
one guest) and ~30 articles: bilingual, English-only and Hindi-only, one featured
(`how-to-study-maths`, Lighthouse), one using every block of the article set, one without headings
and one scheduled 10 minutes ahead. Run after seed_cms (and seed_courses for the course carousel).
"""

from __future__ import annotations

import io
from datetime import timedelta
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.core.files.images import ImageFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image as PILImage
from wagtail.documents.models import Document
from wagtail.images.models import Image
from wagtail.models import Locale

from accounts.roles import WRITER, sync_flags
from blog.content import ensure_blog_pages
from blog.models import ArticleAuthor, ArticlePage, ArticleTag, Author, BlogCategory, BlogIndexPage
from cms.models import HomePage
from cms.site_setup import ensure_translation
from core.seeding import refuse_in_production
from courses.models import Instructor, Tag
from videos.models import VideoAsset

Raw = dict[str, Any]
WRITER_EMAIL = "writer@seed.example.com"

INTRO = {
    "en": "<p>Notes, guides and stories from our teachers: how to study, prepare for exams and "
    "keep learning.</p>",
    "hi": "<p>हमारे शिक्षकों के नोट्स, गाइड और कहानियाँ: कैसे पढ़ें, परीक्षा की तैयारी करें और सीखते रहें।</p>",
}
CATEGORIES = [  # slug, English, Hindi
    ("study-tips", "Study tips", "पढ़ाई के तरीके"),
    ("exam-prep", "Exam preparation", "परीक्षा की तैयारी"),
    ("maths", "Maths", "गणित"),
    ("science", "Science", "विज्ञान"),
    ("art-and-design", "Art and design", "कला और डिज़ाइन"),
    ("institute-news", "Institute news", "संस्थान समाचार"),
]
AUTHORS = [  # slug, name, English bio, Hindi bio
    ("asha-verma", "Asha Verma", "Writes about study habits.", "पढ़ाई की आदतों पर लिखती हैं।"),
    ("ravi-kumar", "Ravi Kumar", "Teaches physics and maths.", "भौतिकी और गणित पढ़ाते हैं।"),
    ("meera-joshi", "Meera Joshi", "Teaches drawing and design.", "ड्राइंग और डिज़ाइन सिखाती हैं।"),
    ("arjun-rao", "Arjun Rao", "Guest writer, former student.", "अतिथि लेखक, पूर्व छात्र।"),
]
TAGS = {
    "board-exam": "Board exam",
    "ncert": "NCERT",
    "basics": "Basics",
    "revision": "Revision",
    "drawing": "Drawing",
}
# slug, English title, Hindi title, languages ("en", "hi" or "both"), category, tags
ARTICLES: list[tuple[str, str, str, str, str, tuple[str, ...]]] = [
    (
        "how-to-study-maths",
        "How to study maths every day",
        "रोज़ गणित कैसे पढ़ें",
        "both",
        "maths",
        ("basics", "revision"),
    ),
    (
        "a-tour-of-article-blocks",
        "A tour of what an article can hold",
        "लेख में क्या-क्या हो सकता है",
        "both",
        "study-tips",
        ("basics",),
    ),
    ("hindi-padhne-ki-aadat", "", "पढ़ने की आदत कैसे बनाएँ", "hi", "study-tips", ("basics",)),
    (
        "board-exam-in-30-days",
        "Board exam revision in 30 days",
        "30 दिनों में बोर्ड परीक्षा की दोहराई",
        "both",
        "exam-prep",
        ("board-exam", "revision"),
    ),
    ("why-fractions-matter", "Why fractions matter", "", "en", "maths", ("basics", "ncert")),
    (
        "drawing-a-face",
        "Drawing a face in five steps",
        "पाँच चरणों में चेहरा बनाना",
        "both",
        "art-and-design",
        ("drawing",),
    ),
    ("vigyan-ke-prayog", "", "घर पर विज्ञान के प्रयोग", "hi", "science", ("ncert",)),
    (
        "a-short-note-on-rest",
        "A short note on rest",
        "आराम पर एक छोटा नोट",
        "both",
        "study-tips",
        (),
    ),
    ("new-batch-at-shreeji", "New evening batch this month", "", "en", "institute-news", ()),
    ("light-and-shadow", "Light and shadow for beginners", "", "en", "science", ("basics",)),
]
TOPICS = [
    ("Making a timetable you keep", "ऐसी समय-सारणी जो निभ सके", "study-tips"),
    ("Reading a question twice", "प्रश्न दो बार पढ़ना", "exam-prep"),
    ("Algebra without fear", "बिना डर के बीजगणित", "maths"),
    ("The water cycle, drawn", "जल चक्र, चित्र में", "science"),
    ("Colour mixing basics", "रंग मिलाने की मूल बातें", "art-and-design"),
]
EXTRA = 20  # numbered articles after the hand-written ones (~30 in all)
SCHEDULED = ("coming-soon-exam-calendar", "The exam calendar for next term")


def _image(title: str, colour: tuple[int, int, int], size: tuple[int, int] = (1600, 900)) -> Image:
    existing = Image.objects.filter(title=title).first()
    if existing:
        return existing
    buffer = io.BytesIO()
    PILImage.new("RGB", size, colour).save(buffer, "PNG")
    return Image.objects.create(title=title, file=ImageFile(buffer, name=f"{title}.png"))


def _colour(n: int) -> tuple[int, int, int]:
    return ((40 + n * 47) % 200, (60 + n * 89) % 200, (90 + n * 31) % 200)


def text(html: str) -> Raw:
    return {"type": "rich_text", "value": {"body": html}}


# Real sentences, not "This is a sample sentence." repeated: text that says nothing embeds close
# to any gibberish query and made meaning search answer nonsense (measured 0.835 vs 0.83 minimum).
SENTENCES = {
    "en": [
        "Read the whole question once, then read it again slowly and underline what it asks.",
        "Short daily practice beats one long session before the exam.",
        "Write the formula first, then put in the numbers and keep the units.",
        "After each chapter, close the book and explain the main idea in your own words.",
        "Mistakes are useful: keep a notebook of the ones you make and look at it every week.",
        "Sleep and a short walk help the brain keep what you studied in the evening.",
        "Old board papers show which topics come up again and how marks are given.",
        "Draw a rough diagram before solving a problem in geometry or physics.",
        "Plan the week on Sunday and leave one free hour for revision.",
        "Ask your teacher about the step you skipped, not only about the final answer.",
    ],
    "hi": [
        "पूरा प्रश्न एक बार पढ़ें, फिर धीरे-धीरे दोबारा पढ़ें और जो पूछा गया है उसे रेखांकित करें।",
        "परीक्षा से पहले एक लंबे सत्र से रोज़ का थोड़ा अभ्यास बेहतर है।",
        "पहले सूत्र लिखें, फिर संख्याएँ रखें और इकाइयाँ न भूलें।",
        "हर अध्याय के बाद किताब बंद करके मुख्य बात अपने शब्दों में समझाएँ।",
        "अपनी गलतियों की एक कॉपी बनाएँ और हर हफ़्ते उसे देखें।",
        "अच्छी नींद और थोड़ी सैर से शाम को पढ़ा हुआ याद रहता है।",
        "पुराने बोर्ड प्रश्नपत्र बताते हैं कि कौन-से विषय बार-बार आते हैं।",
        "ज्यामिति या भौतिकी का प्रश्न हल करने से पहले एक कच्चा चित्र बनाएँ।",
        "रविवार को हफ़्ते की योजना बनाएँ और दोहराई के लिए एक घंटा खाली रखें।",
        "शिक्षक से केवल उत्तर नहीं, वह कदम भी पूछें जो आप छोड़ गए।",
    ],
}


def _prose(title: str, language: str, words: int) -> str:
    """About `words` words of real study advice, starting at a sentence chosen by the title."""
    bank = SENTENCES["hi" if language == "hi" else "en"]
    start = sum(map(ord, title)) % len(bank)
    out: list[str] = []
    n = 0
    while sum(len(s.split()) for s in out) < words:
        out.append(bank[(start + n) % len(bank)])
        n += 1
    return " ".join(out)


def body(title: str, language: str, words: int = 350, headings: bool = True) -> list[Raw]:
    filler = _prose(title, language, max(words // 3, 30))
    first, second = ("शुरुआत", "अगला कदम") if language == "hi" else ("Getting started", "Next step")
    if not headings:
        return [text(f"<p>{title}. {filler}</p>")]
    return [
        text(f"<p>{title}.</p><h2>{first}</h2><p>{filler}</p>"),
        {"type": "callout", "value": {"kind": "tip", "title": "", "body": f"<p>{title}</p>"}},
        text(f"<h2>{second}</h2><p>{filler}</p><h3>{second} 2</h3><p>{filler}</p>"),
    ]


class Command(BaseCommand):
    help = "Seed the demo blog: categories, authors and ~30 articles (development and CI only)"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--volume",
            type=int,
            default=0,
            help="Also make N generated articles `vol-NNNNN` (top-up; for timing, research R15)",
        )
        parser.add_argument(
            "--index", action="store_true", help="Re-index articles for search afterwards"
        )

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("seed_blog")
        if not HomePage.objects.filter(locale__language_code="en").exists():
            raise CommandError("Run seed_cms first (the blog lives under the home page).")
        self.locales = {code: Locale.objects.get(language_code=code) for code in ("en", "hi")}
        self.blogs = self._blogs()
        self.categories = self._categories()
        self.authors = self._authors()
        self.tags = {
            slug: Tag.objects.get_or_create(
                slug=slug, locale=self.locales["en"], defaults={"name": name}
            )[0]
            for slug, name in TAGS.items()
        }
        made = 0
        for n, (slug, en, hi, languages, category, tags) in enumerate(ARTICLES):
            made += self._article(n, slug, en, hi, languages, category, tags)
        for n in range(EXTRA):
            en, hi, category = TOPICS[n % len(TOPICS)]
            languages = ("both", "en", "en", "hi")[n % 4]
            made += self._article(
                len(ARTICLES) + n, f"study-note-{n + 1:02d}", f"{en} ({n + 1})", f"{hi} ({n + 1})",
                languages, category, (list(TAGS)[n % len(TAGS)],),
            )  # fmt: skip
        made += self._scheduled()
        if options.get("volume"):
            made += self._volume(options["volume"])
        if options.get("index"):
            from search import indexing

            result = indexing.rebuild("article", progress=self.stdout.write)
            self.stdout.write(f"Indexed {result.indexed} articles for search.")
        self._warm()
        self.stdout.write(self.style.SUCCESS(f"Blog seeded ({made} new articles)."))

    def _warm(self) -> None:
        """Make the cover renditions of the first list pages now: the first visitor (or a test
        with a timeout) would otherwise wait for them all at once."""
        from blog import api

        for language in self.locales:
            api.blog_payload(language)
            for page in (1, 2):
                api.articles_payload(language, page)

    # ── Blogs and snippets ────────────────────────────────────────────────────────────────

    def _blogs(self) -> dict[str, BlogIndexPage]:
        ensure_blog_pages()
        blogs = {}
        for code in self.locales:
            blog = BlogIndexPage.objects.get(locale=self.locales[code])
            if not blog.live:
                blog.body = [text(INTRO[code])]
                blog.save_revision().publish()
            blogs[code] = blog
        return blogs

    def _categories(self) -> dict[str, BlogCategory]:
        found = {}
        for order, (slug, en, hi) in enumerate(CATEGORIES):
            category = BlogCategory.objects.filter(slug=slug, locale=self.locales["en"]).first()
            if category is None:
                category = BlogCategory.objects.create(
                    slug=slug, name=en, sort_order=order, locale=self.locales["en"]
                )
            if category.get_translation_or_none(self.locales["hi"]) is None:
                translation = category.copy_for_translation(self.locales["hi"])
                translation.name = hi
                translation.save()
            found[slug] = category
        return found

    def _writer(self) -> Any:
        user = get_user_model().objects.filter(email=WRITER_EMAIL).first()
        if user is None:
            user = get_user_model().objects.create_user(
                email=WRITER_EMAIL, password=None, full_name="Asha Verma"
            )
        user.groups.add(Group.objects.get(name=WRITER))
        sync_flags(user)
        return user

    def _authors(self) -> dict[str, Author]:
        links: dict[str, Raw] = {
            "asha-verma": {"user": self._writer()},
            "ravi-kumar": {"instructor": Instructor.objects.filter(locale=self.locales["en"]).first()},  # noqa: E501
        }  # fmt: skip
        found = {}
        for n, (slug, name, bio_en, bio_hi) in enumerate(AUTHORS):
            author = Author.objects.filter(slug=slug, locale=self.locales["en"]).first()
            if author is None:
                photo = _image(f"author-{slug}", _colour(n + 11), (400, 400))
                author = Author.objects.create(
                    slug=slug, name=name, bio=bio_en, photo=photo, locale=self.locales["en"],
                    **links.get(slug, {}),
                )  # fmt: skip
            if author.get_translation_or_none(self.locales["hi"]) is None:
                translation = author.copy_for_translation(self.locales["hi"])
                translation.bio = bio_hi
                translation.save()
            found[slug] = author
        return found

    # ── Articles ──────────────────────────────────────────────────────────────────────────

    def _article(
        self, n: int, slug: str, en: str, hi: str, languages: str, category: str,
        tags: tuple[str, ...] | list[str],
    ) -> int:  # fmt: skip
        original = "hi" if languages == "hi" else "en"
        title = hi if original == "hi" else en
        if ArticlePage.objects.filter(slug=slug, locale=self.locales[original]).exists():
            return 0
        content = self._showcase() if slug == "a-tour-of-article-blocks" else None
        headings = slug != "a-short-note-on-rest"
        page = ArticlePage(
            title=title,
            slug=slug,
            live=False,
            dek=(f"{title}: एक छोटी गाइड" if original == "hi" else f"{title}: a short guide"),
            cover=_image(f"article-{slug}", _colour(n)),
            cover_alt=("किताबों वाली मेज़" if original == "hi" else "A desk with books"),
            body=content or body(title, original, 300 + 40 * (n % 8), headings),
            category=self.categories[category],
            featured=slug == "how-to-study-maths",
        )
        authors = [self.authors[AUTHORS[n % len(AUTHORS)][0]]]
        if n % 5 == 0:
            authors.append(self.authors[AUTHORS[(n + 1) % len(AUTHORS)][0]])
        page.article_authors = [ArticleAuthor(author=a) for a in authors]
        page.article_tags = [ArticleTag(tag=self.tags[t]) for t in tags]
        self.blogs[original].add_child(instance=page)
        page.save_revision().publish()
        published = timezone.now() - timedelta(days=2 * n + 1, hours=n)
        ArticlePage.objects.filter(pk=page.pk).update(published_at=published)
        if languages == "both":
            translation = ensure_translation(
                page, "hi", title=hi, dek=f"{hi}: एक छोटी गाइड", cover_alt="किताबों वाली मेज़",
                body=content or body(hi, "hi", 300, headings),
            )  # fmt: skip
            ArticlePage.objects.filter(pk=translation.pk).update(published_at=published)
        return 1

    def _volume(self, total: int) -> int:
        """Generated articles for timing (research R15): live pages straight from `add_child`
        (no revisions, workflow or publish signals), a third each English, Hindi and bilingual,
        dated over five years. Covers repeat from a small set. Top-up by count of `vol-` pages."""
        have = ArticlePage.objects.filter(slug__startswith="vol-", locale=self.locales["en"])
        have_hi = ArticlePage.objects.filter(
            slug__startswith="vol-", locale=self.locales["hi"], alias_of=None
        )
        start = (
            have.count()
            + have_hi.exclude(translation_key__in=have.values("translation_key")).count()
        )
        covers = [_image(f"volume-{n}", _colour(40 + n)) for n in range(8)]
        categories = list(self.categories.values())
        tags = list(self.tags.values())
        authors = list(self.authors.values())
        now = timezone.now()
        for n in range(start, total):
            en_title, hi_title, _ = TOPICS[n % len(TOPICS)]
            mode = ("en", "hi", "both")[n % 3]
            original = "hi" if mode == "hi" else "en"
            published = now - timedelta(days=(n * 1825) // max(total, 1), hours=n % 24)
            page = self._volume_page(
                n, original, (hi_title if original == "hi" else en_title), covers,
                categories[n % len(categories)], published,
            )  # fmt: skip
            page.article_authors = [ArticleAuthor(author=authors[n % len(authors)])]
            page.article_tags = [ArticleTag(tag=tags[n % len(tags)])]
            self.blogs[original].add_child(instance=page)
            if mode == "both":
                hindi = self._volume_page(
                    n, "hi", hi_title, covers, categories[n % len(categories)], published
                )
                hindi.translation_key = page.translation_key
                hindi.category = (
                    categories[n % len(categories)].get_translation_or_none(self.locales["hi"])
                    or hindi.category
                )
                hindi.article_authors = [ArticleAuthor(author=authors[n % len(authors)])]
                self.blogs["hi"].add_child(instance=hindi)
            if (n + 1) % 500 == 0:
                self.stdout.write(f"  {n + 1}/{total} generated articles")
        return max(total - start, 0)

    def _volume_page(
        self, n: int, language: str, topic: str, covers: list[Image], category: BlogCategory,
        published: Any,
    ) -> ArticlePage:  # fmt: skip
        title = f"{topic} · {n + 1}"
        return ArticlePage(
            title=title,
            slug=f"vol-{n + 1:05d}",
            locale=self.locales[language],
            live=True,
            has_unpublished_changes=False,
            first_published_at=published,
            last_published_at=published,
            published_at=published,
            dek=f"{title}: " + ("एक छोटी गाइड" if language == "hi" else "a short guide"),
            cover=covers[n % len(covers)],
            cover_alt="किताबों वाली मेज़" if language == "hi" else "A desk with books",
            body=body(title, language, 250 + 30 * (n % 6)),
            category=category,
        )

    def _scheduled(self) -> int:
        slug, title = SCHEDULED
        if ArticlePage.objects.filter(slug=slug).exists():
            return 0
        page = ArticlePage(
            title=title, slug=slug, live=False, dek=f"{title}: dates and tips",
            cover=_image(f"article-{slug}", _colour(99)), cover_alt="A wall calendar",
            body=body(title, "en"), category=self.categories["exam-prep"],
            go_live_at=timezone.now() + timedelta(minutes=10),
        )  # fmt: skip
        page.article_authors = [ArticleAuthor(author=self.authors["ravi-kumar"])]
        self.blogs["en"].add_child(instance=page)
        page.save_revision().publish()  # waits for go_live_at (publish_scheduled)
        return 1

    def _showcase(self) -> list[Raw]:
        """Every block of the article set at least once (contracts/blocks.md)."""
        image = _image("article-showcase-figure", (30, 90, 140))
        picture = {"image": image.pk, "alt": "A blue sample picture", "decorative": False}
        document = Document.objects.filter(title="Sample worksheet").first() or (
            Document.objects.create(
                title="Sample worksheet",
                file=ContentFile(b"%PDF-1.4 sample", name="sample-worksheet.pdf"),
            )
        )
        playable = next((v for v in VideoAsset.objects.order_by("pk") if v.is_playable), None)
        video = (
            {"provider": "library", "video": playable.pk, "title": "A sample lesson video"}
            if playable
            else {
                "provider": "youtube",
                "url": "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
                "title": "A sample video",
            }
        )
        link = {"label": "Browse courses", "url": "/courses"}
        return [
            {"type": "heading", "value": {"eyebrow": "Tour", "title": "What an article can hold", "subtitle": "Every block, once.", "align": "start", "level": "h2"}},  # noqa: E501
            text("<p>Articles use the lesson blocks plus a few layout blocks.</p>"),
            {"type": "callout", "value": {"kind": "note", "title": "Note", "body": "<p>Callouts highlight one idea.</p>"}},  # noqa: E501
            {"type": "code", "value": {"language": "python", "code": "print('hello')"}},
            {"type": "math", "value": {"latex": "a^2 + b^2 = c^2", "caption": "Pythagoras"}},
            {"type": "table", "value": {"caption": "Marks", "header_row": True, "rows": "Subject | Marks\nMaths | 90\nScience | 85"}},  # noqa: E501
            {"type": "tabs", "value": {"tabs": [{"title": "One", "blocks": [text("<p>First tab</p>")]}, {"title": "Two", "blocks": [text("<p>Second tab</p>")]}]}},  # noqa: E501
            {"type": "figure", "value": {"image": picture, "caption": "A figure"}},
            {"type": "video", "value": video},
            {"type": "quote", "value": {"style": "pull", "text": "Practice a little every day.", "author": "Ravi Kumar"}},  # noqa: E501
            {"type": "downloads", "value": {"heading": "Worksheets", "items": [{"document": document.pk, "label": "Sample worksheet"}]}},  # noqa: E501
            {"type": "faq", "value": {"heading": "Questions", "items": [{"question": "How long?", "answer": "<p>Ten minutes a day.</p>"}], "faq_schema": False}},  # noqa: E501
            {"type": "divider", "value": {"style": "dots"}},
            {"type": "image_text", "value": {"image": picture, "image_position": "left", "title": "Picture and words", "body": "<p>Side by side.</p>", "cta": {"link": link, "style": "outline", "size": "md", "icon": ""}}},  # noqa: E501
            {"type": "gallery", "value": {"variant": "grid", "heading": "Gallery", "items": [{"image": picture, "caption": "One"}, {"image": picture, "caption": "Two"}]}},  # noqa: E501
            {"type": "columns", "value": {"ratio": "1-1", "columns": [{"blocks": [text("<p>Left</p>")]}, {"blocks": [text("<p>Right</p>")]}]}},  # noqa: E501
            {"type": "cta_banner", "value": {"variant": "simple", "title": "Keep learning", "body": "Free courses in English and Hindi.", "buttons": [{"link": link, "style": "solid", "size": "lg", "icon": "arrow-right"}]}},  # noqa: E501
            {"type": "course_carousel", "value": {"heading": "Courses", "source": "newest", "subject": None, "tag": None, "courses": [], "limit": 4, "card_size": "m", "see_all": True}},  # noqa: E501
            {"type": "article_list", "value": {"heading": "More to read", "source": "category", "category": self.categories["study-tips"].pk, "tag": None, "articles": [], "count": 3, "layout": "list", "more_link": True}},  # noqa: E501
            {"type": "upi_donation", "value": {"variant": "compact", "heading": "Support free classes", "appeal": "", "amounts": []}},  # noqa: E501
            # slice 018a: a Section stays in the article column; its columns stack sooner there
            {"type": "button_row", "value": {"align": "center", "buttons": [{"link": link, "style": "solid", "size": "md", "icon": "book-open"}, {"link": {"label": "Ask a question", "url": "/answers"}, "style": "link", "size": "md", "icon": ""}]}},  # noqa: E501
            {"type": "section", "value": {"layout": "2-1", "align": "center", "columns": [{"blocks": [text("<p>A section groups blocks side by side.</p>")]}, {"blocks": [{"type": "callout", "value": {"kind": "tip", "title": "", "body": "<p>On a phone they stack.</p>"}}]}], "options": {"theme": "accent"}}},  # noqa: E501
        ]  # fmt: skip
