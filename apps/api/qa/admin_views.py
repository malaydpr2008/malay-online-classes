"""The decision page of a suggested question (FR-011, FR-012, research R7).

Staff never edit a suggestion directly: every change goes through `services`, so the state table,
the audit log and the answered email hold whatever screen is used.
"""

from __future__ import annotations

from typing import Any

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpRequest, HttpResponse, HttpResponseBase
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.text import slugify
from django.views.generic import TemplateView
from wagtail.admin.views.generic.base import WagtailAdminTemplateMixin

from courses.public import public_subjects

from . import errors, services
from .models import QuestionPage, QuestionSuggestion
from .public import public_questions
from .site_setup import ensure_answers_index

PERMISSION = "qa.review_suggestion"
Status = QuestionSuggestion.Status


class DeclineForm(forms.Form):
    reason = forms.ChoiceField(choices=QuestionSuggestion.DeclineReason.choices)
    note = forms.CharField(
        label="Note to the learner (optional)",
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Shown in their account, in the language you write it",
    )
    question = forms.ModelChoiceField(
        label="Existing answer (optional)",
        queryset=QuestionPage.objects.none(),
        required=False,
        help_text="For “Already answered”: the learner gets a link to it",
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        field: Any = self.fields["question"]
        field.queryset = public_questions().order_by("title")


def unique_slug(title: str) -> str:
    base = slugify(title)[:60].strip("-") or "question"
    slug, n = base, 2
    while QuestionPage.objects.filter(slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


@transaction.atomic
def draft_from(suggestion: QuestionSuggestion) -> QuestionPage:
    """A draft Question prefilled from the suggestion, or the one already made from it."""
    existing = QuestionPage.objects.filter(
        source_suggestion=suggestion, locale__language_code="en"
    ).first()
    if existing is not None:
        return existing
    subject = suggestion.subject or public_subjects().order_by("sort_order", "name").first()
    if subject is None:
        raise errors.not_allowed()
    page = QuestionPage(
        title=suggestion.title,
        slug=unique_slug(suggestion.title),
        question=suggestion.details or suggestion.title,
        subject=subject,
        source_suggestion=suggestion,
        live=False,
    )
    ensure_answers_index().add_child(instance=page)
    page.save_revision()
    return page


class SuggestionDecideView(WagtailAdminTemplateMixin, TemplateView):
    template_name = "qa/admin/decide.html"
    header_icon = "help"

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        if not request.user.has_perm(PERMISSION):
            raise PermissionDenied
        self.suggestion = get_object_or_404(
            QuestionSuggestion.objects.select_related("user", "subject", "question", "decided_by"),
            pk=kwargs["pk"],
        )
        return super().dispatch(request, *args, **kwargs)

    def get_page_title(self) -> str:
        return "Suggested question"

    def get_page_subtitle(self) -> str:
        return self.suggestion.title

    @property
    def list_url(self) -> str:
        return reverse("wagtailsnippets_qa_questionsuggestion:list")

    def get_breadcrumbs_items(self) -> list[dict[str, str]]:
        return [
            *self.breadcrumbs_items,
            {"url": self.list_url, "label": "Suggested questions"},
            {"url": "", "label": self.get_page_title()},
        ]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        suggestion = self.suggestion
        drafts = QuestionPage.objects.filter(
            source_suggestion=suggestion, locale__language_code="en"
        )
        context.update(
            suggestion=suggestion,
            asker=suggestion.user.full_name or suggestion.user.email,
            decline_form=kwargs.get("decline_form") or DeclineForm(),
            can_accept=suggestion.status == Status.NEW,
            can_decline=suggestion.status in services.OPEN,
            can_reopen=suggestion.status == Status.DECLINED,
            can_create=suggestion.status in services.OPEN,
            drafts=drafts,
            list_url=self.list_url,
        )
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        action = request.POST.get("action")
        pk = self.suggestion.pk
        try:
            if action == "accept":
                services.accept(pk, request.user)
                messages.success(request, "Accepted. Create the Question when you're ready.")
            elif action == "reopen":
                services.reopen(pk, request.user)
                messages.success(request, "Reopened as new.")
            elif action == "decline":
                form = DeclineForm(request.POST)
                if not form.is_valid():
                    return self.render_to_response(self.get_context_data(decline_form=form))
                data = form.cleaned_data
                services.decline(pk, request.user, data["reason"], data["note"], data["question"])
                messages.success(request, "Declined. The learner sees the reason in their account.")
            elif action == "create":
                if self.suggestion.status == Status.NEW:
                    services.accept(pk, request.user)
                page = draft_from(self.suggestion)
                return redirect("wagtailadmin_pages:edit", page.pk)
            else:
                raise errors.not_allowed()
        except errors.QaError:
            messages.error(request, "Someone else has already handled this suggestion.")
        return redirect(request.path)
