"""Old URLs keep working after a rename or move (US6, FR-028, research R11).

Redirects are Wagtail `Redirect` rows with a locale-free `old_path`. Page redirects point at the
*page*, so the target is computed when the redirect is looked up: chains (A → B → C) resolve in one
hop and never loop. Snippet pages (subjects, paths) point at a link, updated on later renames.
English pages count: Hindi versions share the English paths. When an item written in Hindi first
gets an English version with another slug, the Hindi slug's address redirects to it (slice 018d).
"""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from wagtail.contrib.redirects.models import Redirect
from wagtail.models import Page
from wagtail.signals import page_published, post_page_move

from cms.paths import DEFAULT_LANGUAGE, site_root

from .models import ChapterPage, CoursePage, LearningPath, LessonPage, Subject, course_of
from .paths import is_masterclass

SNIPPET_PREFIX = {Subject: "/subjects/", LearningPath: "/paths/"}


def path_from_url_path(page: Page, url_path: str) -> str | None:
    """The public path a (specific, English) page has, or had, at `url_path`."""
    from blog.models import ArticlePage  # slice 018; articles may live in either language's tree

    if isinstance(page, ArticlePage):
        segments = [part for part in url_path.split("/") if part]
        if len(segments) >= 3 and segments[-2] == "blog":
            return f"/blog/{segments[-1]}"
        return None
    root = site_root()
    if root is None or not url_path.startswith(root.url_path):
        return None
    parts = [part for part in url_path[len(root.url_path) :].split("/") if part]
    if isinstance(page, (CoursePage, ChapterPage, LessonPage)):
        if len(parts) < 2 or parts[0] != "courses":
            return None
        course = page if isinstance(page, CoursePage) else course_of(page)
        if course is not None and is_masterclass(course):  # 004: one page per masterclass
            return f"/masterclass/{parts[1]}" if not isinstance(page, ChapterPage) else None
        if isinstance(page, CoursePage):
            return f"/courses/{parts[1]}"
        if isinstance(page, LessonPage) and len(parts) >= 4:
            return f"/courses/{parts[1]}/{parts[3]}"
        return None  # chapters have no page of their own
    from qa.models import QuestionPage  # slice 007; qa builds on courses, so imported late

    if isinstance(page, QuestionPage):
        return f"/answers/{parts[1]}" if len(parts) >= 2 and parts[0] == "answers" else None
    from cms.models import BasePage

    if isinstance(page, BasePage):
        return "/" + "/".join(parts) if parts else "/"
    return None


def _is_english(page: Page) -> bool:
    """Pages whose paths count: English pages, and blog articles in any language (ADR-0016)."""
    if page.specific_class is not None and page.specific_class.__name__ == "ArticlePage":
        return True
    return bool(page.locale_id) and page.locale.language_code == DEFAULT_LANGUAGE


def _record(page: Page, old_path: str | None, new_path: str | None) -> None:
    if not old_path or not new_path or old_path == new_path:
        return
    old_path = Redirect.normalise_path(old_path)
    Redirect.objects.update_or_create(
        old_path=old_path,
        site=None,
        defaults={"redirect_page": page, "redirect_link": "", "is_permanent": True},
    )


def record_page_change(page: Page, old_prefix: str, new_prefix: str) -> None:
    """Redirect every live page of the subtree from its old to its new public path.

    Each item's url_path may already be new (the moved or renamed page; descendants after a move)
    or still old (descendants during a rename's post_save): both are mapped.
    """
    subtree = Page.objects.descendant_of(page, inclusive=True).live().specific()
    for item in subtree:
        if item.url_path.startswith(new_prefix):
            new_url = item.url_path
            old_url = old_prefix + item.url_path[len(new_prefix) :]
        elif item.url_path.startswith(old_prefix):
            old_url = item.url_path
            new_url = new_prefix + item.url_path[len(old_prefix) :]
        else:
            continue
        _record(item, path_from_url_path(item, old_url), path_from_url_path(item, new_url))


@receiver(pre_save)
def remember_old_slug(sender: Any, instance: Any, **kwargs: Any) -> None:
    update_fields = kwargs.get("update_fields")
    if update_fields is not None and "slug" not in update_fields:
        return  # e.g. save_revision(): the slug isn't written yet
    if isinstance(instance, Page) and instance.pk and instance.depth and _is_english(instance):
        before = Page.objects.filter(pk=instance.pk).values("slug", "url_path", "live").first()
        if before and before["slug"] != instance.slug and before["live"]:
            instance._redirect_from = before["url_path"]
    elif isinstance(instance, (Subject, LearningPath)) and instance.pk:
        before = type(instance).objects.filter(pk=instance.pk).values("slug").first()
        if before and before["slug"] != instance.slug:
            instance._redirect_from = before["slug"]


@receiver(post_save)
def record_rename(sender: Any, instance: Any, **kwargs: Any) -> None:
    old = getattr(instance, "_redirect_from", None)
    if not old:
        return
    del instance._redirect_from
    if isinstance(instance, Page):
        record_page_change(instance.specific, old, instance.url_path)
        return
    if instance.locale.language_code != DEFAULT_LANGUAGE:
        return
    prefix = SNIPPET_PREFIX[type(instance)]
    old_path, new_path = f"{prefix}{old}", f"{prefix}{instance.slug}"
    # earlier redirects to the old path now go straight to the new one (no chains)
    Redirect.objects.filter(redirect_link=old_path).update(redirect_link=new_path)
    Redirect.objects.update_or_create(
        old_path=Redirect.normalise_path(old_path),
        site=None,
        defaults={"redirect_page": None, "redirect_link": new_path, "is_permanent": True},
    )
    Redirect.objects.filter(old_path=Redirect.normalise_path(new_path)).delete()


@receiver(post_page_move)
def record_move(sender: Any, instance: Any, **kwargs: Any) -> None:
    before, after = kwargs.get("url_path_before"), kwargs.get("url_path_after")
    if before and after and before != after and _is_english(instance) and instance.live:
        record_page_change(instance.specific, before, after)


@receiver(page_published)
def drop_shadowed(sender: Any, instance: Any, **kwargs: Any) -> None:
    """A live page wins over a stale redirect at its own path (US6-4)."""
    page = instance.specific
    if _is_english(page):
        path = path_from_url_path(page, page.url_path)
        if path:
            Redirect.objects.filter(old_path=Redirect.normalise_path(path)).delete()


@receiver(page_published)
def record_lead_change(sender: Any, instance: Any, **kwargs: Any) -> None:
    """An item written in Hindi first had the Hindi slug as its address; when its English version
    is published under another slug, the English one takes the address (slice 018d research R3), so
    the old address redirects to it (FR-005)."""
    page = instance.specific
    if not _is_english(page) or page.specific_class.__name__ == "ArticlePage":
        return  # articles keep one address per version (ADR-0016)
    new_path = path_from_url_path(page, page.url_path)
    if not new_path or new_path == "/":
        return
    base = new_path.rsplit("/", 1)[0]
    others = Page.objects.live().filter(translation_key=page.translation_key).exclude(pk=page.pk)
    for slug in set(others.exclude(slug=page.slug).values_list("slug", flat=True)):
        _record(page, f"{base}/{slug}", new_path)


def resolve(path: str) -> str | None:
    """The current public path an old path redirects to, or None."""
    from .public import public_courses, public_lessons

    redirect = (
        Redirect.objects.filter(old_path=Redirect.normalise_path(path), is_permanent=True)
        .select_related("redirect_page")
        .first()
    )
    if redirect is None:
        return None
    if redirect.redirect_link:
        return str(redirect.redirect_link)
    page = redirect.redirect_page.specific if redirect.redirect_page else None
    if page is None or not page.live:
        return None
    target = path_from_url_path(page, page.url_path)
    if isinstance(page, CoursePage) and not public_courses().filter(pk=page.pk).exists():
        return None
    if isinstance(page, LessonPage):
        course = CoursePage.objects.filter(pk__in=page.get_ancestors().values("pk")).first()
        public = course and public_courses().filter(pk=course.pk).exists()
        if not public or page.pk not in {lesson.pk for lesson in public_lessons(course)}:
            return None
    from qa.models import QuestionPage
    from qa.public import is_public

    if isinstance(page, QuestionPage) and not is_public(page):
        return None
    from blog.models import ArticlePage
    from blog.public import public_articles

    if isinstance(page, ArticlePage) and not public_articles().filter(pk=page.pk).exists():
        return None
    return target
