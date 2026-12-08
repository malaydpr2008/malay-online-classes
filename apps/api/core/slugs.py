"""Slugs that fill themselves (slice 018b US4, research R9).

Slugs are English letters, digits and hyphens (FR-012), but the admin proposes a Devanagari slug for
a Hindi title and then refuses it. `SlugFromTitleMixin` (page and snippet forms) replaces an empty
slug, or the admin's own Unicode proposal (same letters as the title), with
`slugify(to_latin(title))`, made unique with `-2`, `-3`… A slug the person typed is kept (a typed
Devanagari slug still gets the message below), and a published page's slug never changes: its slug
is never empty and the admin stops proposing once a page is live.
"""

import unicodedata
from collections.abc import Callable
from typing import Any

from django.utils.text import slugify
from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.panels import TitleFieldPanel

from .transliterate import to_latin

ASCII_SLUG_MESSAGE = "Use English letters, digits and hyphens only (transliterate Hindi titles)."


def ascii_slug_error(slug: str) -> str | None:
    """FR-012: slugs are ASCII (Hindi titles get a transliterated English slug)."""
    return ASCII_SLUG_MESSAGE if slug and not slug.isascii() else None


def _letters(text: str) -> str:
    """Letters and digits only: the admin's Unicode proposal drops punctuation, spaces and vowel
    signs (Wagtail's script keeps letters and digits), so this tells its proposal from a slug
    someone typed."""
    return "".join(char for char in unicodedata.normalize("NFC", text.lower()) if char.isalnum())


def slug_from(text: str, max_length: int = 255) -> str:
    return slugify(to_latin(text))[:max_length].strip("-")


def free_slug(base: str, is_free: Callable[[str], bool], max_length: int = 255) -> str:
    """`base`, or `base-2`, `base-3`… (shortened to fit) for the first one `is_free` accepts."""
    slug, n = base, 2
    while not is_free(slug):
        suffix = f"-{n}"
        slug = base[: max_length - len(suffix)].rstrip("-") + suffix
        n += 1
    return slug


class SlugFromTitleMixin:
    """For a Wagtail admin form (page or snippet) with a `slug` field."""

    slug_source = "title"
    # pages: refuse an address another item uses in the other language's tree (slice 018d R6);
    # a form with its own check of the same rule (articles: `blog.paths.slug_taken`) turns it off
    check_address_clash = True

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._fill_slug()

    def slug_is_free(self, slug: str) -> bool:
        """Pages: no sibling uses it, and no other item in the other language's tree has this
        address (slice 018d research R6). Snippet and other forms override this."""
        form: Any = self
        parent = self._page_parent()
        if parent is None:
            return True
        if parent.get_children().filter(slug=slug).exclude(pk=form.instance.pk).exists():
            return False
        from .addresses import clash

        return clash(slug, parent, form.instance) is None

    def _page_parent(self) -> Any:
        form: Any = self
        if not hasattr(form, "parent_page"):
            return None
        return form.parent_page if form.instance.pk is None else form.instance.get_parent()

    def _fill_slug(self) -> None:
        form: Any = self
        if not form.is_bound or "slug" not in form.fields:
            return
        source = (form.data.get(self.slug_source) or "").strip()
        slug = (form.data.get("slug") or "").strip()
        if not source:
            return
        if slug and (slug.isascii() or _letters(slug) != _letters(source)):
            return  # typed by the person: kept (a typed Devanagari slug gets the usual message)
        max_length = getattr(form.fields["slug"], "max_length", None) or 255
        base = slug_from(source, max_length)
        if not base:
            return  # nothing readable (emoji only): the person is asked for a slug as before
        data = form.data.copy()
        data["slug"] = free_slug(base, self.slug_is_free, max_length)
        setattr(form, "data", data)  # noqa: B010 (keeps the stub's type for mypy)

    def clean(self) -> dict[str, Any]:
        cleaned: dict[str, Any] = super().clean()  # type: ignore[misc]
        form: Any = self
        slug = cleaned.get("slug") or ""
        parent = self._page_parent()
        if self.check_address_clash and parent is not None and slug and "slug" not in form._errors:
            from .addresses import clash, clash_message

            other = clash(slug, parent, form.instance)
            if other is not None:
                # one address, one page: in either language (slice 018d FR-004, research R6)
                form.add_error("slug", clash_message(other))
        if "slug" in form._errors and ascii_slug_error(form.data.get("slug") or ""):
            # a snippet's SlugField refuses it first with Django's wording: say what pages say
            # (FR-017) (page forms allow Unicode in the field and add this message in their own
            # clean)
            del form._errors["slug"]
            form.add_error("slug", ASCII_SLUG_MESSAGE)
        return cleaned


class SnippetSlugMixin(SlugFromTitleMixin):
    """Snippets: the slug follows the name; free = no item of the same kind and language uses it."""

    slug_source = "name"

    def slug_is_free(self, slug: str) -> bool:
        form: Any = self
        items = type(form.instance)._default_manager.filter(slug=slug)
        locale_id = getattr(form.instance, "locale_id", None)
        if locale_id:
            items = items.filter(locale_id=locale_id)
        return not items.exclude(pk=form.instance.pk).exists()


class SnippetSlugForm(SnippetSlugMixin, WagtailAdminModelForm):
    pass


class TitledSnippetSlugForm(SnippetSlugForm):
    slug_source = "title"


class NameFieldPanel(TitleFieldPanel):
    """A snippet's name (or title) that fills its slug in the browser while the item is being
    created; never on edit, so renaming a tag or a subject keeps its address."""

    def __init__(self, field_name: str, **kwargs: Any) -> None:
        kwargs.setdefault("classname", "")
        kwargs.setdefault("placeholder", False)
        super().__init__(field_name, **kwargs)

    class BoundPanel(TitleFieldPanel.BoundPanel):
        def get_should_apply(self) -> bool:
            return self.instance is None or self.instance.pk is None
