"""The article form (research R5, R8): the "Start from" template, the slug rule across both blogs,
and the writer's own author profile pre-selected. Fields needed to submit or publish are required on
the model; Wagtail defers them on draft saves (FR-024)."""

from __future__ import annotations

from typing import Any

from django import forms
from django.utils.text import slugify
from wagtail.admin.forms import WagtailAdminPageForm

from courses.models import ascii_slug_error

from . import starters
from .paths import RESERVED_ARTICLE_SLUGS, slug_taken

SLUG_TAKEN = "This address is already used by another article. Choose another slug."
SLUG_RESERVED = "“{slug}” is used by the blog's own pages. Choose another slug."


class ArticlePageForm(WagtailAdminPageForm):
    start_from = forms.ChoiceField(
        choices=starters.CHOICES,
        required=False,
        label="Start from",
        help_text="Fills an empty article with a starting layout you can change freely",
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._fill_slug_from_title()
        if self.instance.pk:  # templates only when creating
            self.fields.pop("start_from", None)
        self.default_author = self._own_author() if not self.instance.pk else None

    def _fill_slug_from_title(self) -> None:
        """A draft needs only a title (FR-024): an empty slug follows the title, as the admin's own
        script does when the title field loses focus. A Devanagari title gives no ASCII slug, so the
        writer is still asked for one."""
        data: Any = self.data
        if not self.is_bound or data.get("slug") or not data.get("title"):
            return
        slug = slugify(data["title"])[:255].strip("-")
        if slug:
            data = data.copy()
            data["slug"] = slug
            setattr(self, "data", data)  # noqa: B010 (keeps the stub's type for mypy)

    def defer_required_fields(self) -> None:
        """On a draft save the author row the panel always shows may stay empty; it is dropped."""
        super().defer_required_fields()
        for form in self._author_forms():
            form.fields["author"].required = False

    def restore_required_fields(self) -> None:
        super().restore_required_fields()
        for form in self._author_forms():
            form.fields["author"].required = True

    def _author_forms(self) -> list[Any]:
        formset = self.formsets.get("article_authors")
        return [form for form in formset.forms if "author" in form.fields] if formset else []

    def _own_author(self) -> Any:
        from .models import Author

        user = getattr(self, "for_user", None)
        if user is None or not user.is_authenticated:
            return None
        language = self.parent_page.locale.language_code if self.parent_page else None
        profiles = Author.objects.filter(user=user)
        return profiles.filter(locale__language_code=language).first() or profiles.first()

    def _authors_chosen(self) -> int:
        formset = self.formsets.get("article_authors")
        if formset is None:
            return 0
        return sum(
            1
            for form in formset.forms
            if form.is_valid()
            and form.cleaned_data.get("author")
            and not form.cleaned_data.get("DELETE")
        )

    def is_valid(self) -> bool:
        # A writer with a linked profile counts as the first author when none was chosen
        formset = self.formsets.get("article_authors")
        if self.default_author is not None and formset is not None and self._authors_chosen() == 0:
            formset.min_num = 0
        valid = super().is_valid()
        if valid and self.is_deferred_validation:
            for form in self._author_forms():
                if not form.cleaned_data.get("author"):
                    form.cleaned_data["DELETE"] = True  # an empty row is no author
        return valid

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        slug = cleaned.get("slug") or ""
        error = ascii_slug_error(slug)
        if error:
            self.add_error("slug", error)
        elif slug.lower() in RESERVED_ARTICLE_SLUGS:
            self.add_error("slug", SLUG_RESERVED.format(slug=slug))
        elif slug and slug_taken(slug, self.instance.translation_key, exclude_pk=self.instance.pk):
            self.add_error("slug", SLUG_TAKEN)
        return cleaned

    def save(self, commit: bool = True) -> Any:
        page = super().save(commit=False)
        template = self.cleaned_data.get("start_from") or ""
        if template and not page.body:
            language = self.parent_page.locale.language_code if self.parent_page else "en"
            page.body = starters.body(template, language)
        if self.default_author is not None and not page.article_authors.exists():
            from .models import ArticleAuthor

            page.article_authors.add(ArticleAuthor(author=self.default_author))
        if commit:
            page.save()
        return page
