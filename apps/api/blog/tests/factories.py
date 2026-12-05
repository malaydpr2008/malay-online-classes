"""Builders for blog tests: both blogs, categories, authors and articles in either language."""

from __future__ import annotations

from typing import Any

from wagtail.models import Locale

from blog.content import ensure_blog_pages
from blog.models import ArticleAuthor, ArticlePage, ArticleTag, Author, BlogCategory, BlogIndexPage
from cms.site_setup import ensure_translation
from courses.tests.factories import make_image, rich_text, site, tag


def blog_site(*, publish: bool = True) -> dict[str, Any]:
    """The site with both blogs (published unless `publish=False`)."""
    pages = site()
    ensure_blog_pages()
    for index in BlogIndexPage.objects.all():
        if publish and not index.live:
            index.save_revision().publish()
    pages["blog"] = blog_index("en")
    pages["blog_hi"] = blog_index("hi")
    return pages


def blog_index(language: str) -> BlogIndexPage:
    return BlogIndexPage.objects.get(locale__language_code=language)


def category(
    name: str = "Study tips", slug: str = "study-tips", language: str = "en"
) -> BlogCategory:
    locale = Locale.objects.get(language_code=language)
    found = BlogCategory.objects.filter(slug=slug, locale=locale).first()
    return found or BlogCategory.objects.create(name=name, slug=slug, locale=locale)


def author(name: str = "Asha Verma", slug: str = "asha-verma", **fields: Any) -> Author:
    language = fields.pop("language", "en")
    locale = Locale.objects.get(language_code=language)
    found = Author.objects.filter(slug=slug, locale=locale).first()
    return found or Author.objects.create(name=name, slug=slug, locale=locale, **fields)


def article(
    title: str = "How to study maths",
    slug: str = "how-to-study-maths",
    *,
    language: str = "en",
    publish: bool = True,
    authors: tuple[Author, ...] | None = None,
    tags: tuple[str, ...] = (),
    words: int = 400,
    **fields: Any,
) -> ArticlePage:
    """An article in `language`'s blog (a one-language article unless translated later)."""
    values: dict[str, Any] = {
        "dek": f"{title}: a short guide",
        "cover": make_image(),
        "cover_alt": "A desk with books",
        "body": [rich_text("<h2>First</h2><p>" + " ".join(["word"] * words) + "</p>")],
        **fields,
    }
    values.setdefault("category", category())
    page = ArticlePage(title=title, slug=slug, live=False, **values)
    page.article_authors = [ArticleAuthor(author=a) for a in (authors or (author(),))]
    page.article_tags = [
        ArticleTag(tag=tag(name=s.replace("-", " ").title(), slug=s)) for s in tags
    ]
    blog_index(language).add_child(instance=page)
    revision = page.save_revision()
    if publish:
        revision.publish()
    page.refresh_from_db()
    return page


def translate(page: ArticlePage, language: str = "hi", title: str = "गणित कैसे पढ़ें") -> ArticlePage:
    """A published translation of `page` (shares its translation_key)."""
    translated = ensure_translation(page, language, title=title, dek="एक छोटी गाइड")
    translated.refresh_from_db()
    return translated
