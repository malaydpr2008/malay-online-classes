"""The institute service (formerly Vidya Setu) in the staff area (contracts/workspace.md): the owner
decides about institutes, and sees states and totals. Never a list of an institute's people
(FR-016).

Every action is a POST that ends in a redirect with one message.
"""

from __future__ import annotations

from typing import Any, cast

from django.conf import settings
from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseBase
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse

from accounts.models import User
from telegram.models import TelegramAccount
from workspace.views import WorkspacePage

from . import addresses, pages, services
from .api import invite_url
from .models import (
    RUN_SETU,
    Institute,
    PagePicture,
    Paper,
    Person,
    PublicPage,
    Record,
    Role,
    SetuSettings,
    Student,
)

RECORDS_SHOWN = 50
REASON_MAX = 500
Status = Institute.Status
# What happened to the institute itself. What its people did among themselves stays with its heads.
OWNERS_ACTIONS = [
    Record.Action.APPLIED,
    Record.Action.CORRECTED,
    Record.Action.APPROVED,
    Record.Action.DECLINED,
    Record.Action.PAUSED,
    Record.Action.RESUMED,
    Record.Action.BRAND_CENTRE_SET,
    Record.Action.BRAND_CENTRE_CLEARED,
    Record.Action.RENAMED,
    Record.Action.HEAD_LINK,
    Record.Action.PAGE_SENT,
    Record.Action.PAGE_PUBLISHED,
    Record.Action.PAGE_RETURNED,
]

WHY_NOT = {
    "already_decided": "This application was already decided.",
    "applicant_gone": "The person who applied deleted their account. Nobody could be the head.",
    "reason_missing": "Write the reason. The institute reads it.",
    "name_missing": "Write the name.",
    "not_open": "The institute isn't open.",
    "not_paused": "The institute isn't paused.",
    "page_changed": "The page was changed or decided meanwhile. Look at it again.",
}


def waiting() -> Any:
    return Institute.objects.filter(status=Status.WAITING).order_by("applied_at", "pk")


def without_head() -> list[Institute]:
    """Approved, but nobody is left who could lead it."""
    count = Person.objects.headcount()
    rows = Institute.objects.filter(status__in=[Status.APPROVED, Status.PAUSED])
    return [row for row in rows if count.get(row.pk, (0, 0))[1] == 0]


class SetuPage(WorkspacePage):
    permission = RUN_SETU
    header_icon = "home"
    http_method_names = ["get", "head", "options", "post"]

    @property
    def owner(self) -> User:
        return cast(User, self.request.user)


class InstitutesPage(SetuPage):
    template_name = "setu/institutes.html"
    page_title = "Shreeji Tutorials"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        count = Person.objects.headcount()
        others = Institute.objects.exclude(status=Status.WAITING)
        context.update(
            waiting=waiting().select_related("applied_by"),
            rows=[
                {
                    "institute": row,
                    "people": count.get(row.pk, (0, 0))[0],
                    "no_head": row.was_approved and count.get(row.pk, (0, 0))[1] == 0,
                }
                for row in others
            ],
            pages=PublicPage.objects.waiting(),
            open_to_members=SetuSettings.load().open_to_members,
        )
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        if request.POST.get("action") != "who":
            raise Http404
        found = SetuSettings.load()
        found.open_to_members = request.POST.get("who") == "members"
        found.save()
        messages.success(request, "Saved.")
        return redirect("setu:institutes")


class InstitutePage(SetuPage):
    template_name = "setu/institute.html"

    @property
    def institute(self) -> Institute:
        if not hasattr(self, "_institute"):
            rows = Institute.objects.select_related("applied_by", "decided_by")
            self._institute = get_object_or_404(rows, pk=self.kwargs["pk"])
        return self._institute

    def get_page_title(self) -> str:
        return self.institute.name

    def crumbs(self) -> list[tuple[str, str]]:
        return [("Shreeji Tutorials", reverse("setu:institutes")), (self.institute.name, "")]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        institute = self.institute
        people, heads = Person.objects.headcount().get(institute.pk, (0, 0))
        applicant = institute.applied_by
        telegram = TelegramAccount.objects.filter(user=applicant).first() if applicant else None
        records = Record.objects.of(institute).filter(action__in=OWNERS_ACTIONS)
        links = self.request.session.get("setu_head_links", {})
        link = links.pop(str(institute.pk), None)
        if link:
            self.request.session["setu_head_links"] = links  # shown this one time
        page = pages.page_of(institute)
        context.update(
            institute=institute,
            page=page,
            page_shown=pages.shown(institute, pages.content(page)),
            page_address=f"{settings.SITE_URL}{addresses.public(institute)}",
            applicant=applicant,
            telegram=telegram,
            paper=Paper.objects.of(institute).defer("content").first(),
            people=people,
            heads=heads,
            students=Student.objects.headcount().get(institute.pk, 0),
            records=records.select_related("actor")[:RECORDS_SHOWN],
            head_link=link,
        )
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        institute, owner = self.institute, self.owner
        action = request.POST.get("action")
        reason = request.POST.get("reason", "").strip()[:REASON_MAX]
        try:
            if action == "approve":
                services.approve(institute, owner)
                said = f"{institute.name} is approved. Its head was told."
            elif action == "decline":
                services.decline(institute, owner, reason)
                said = f"{institute.name} is declined. The applicant reads your reason."
            elif action == "pause":
                services.pause(institute, owner, reason)
                said = f"{institute.name} is paused. Its heads read your reason."
            elif action == "resume":
                services.resume(institute, owner)
                said = f"{institute.name} is open again."
            elif action == "rename":
                services.rename(institute, owner, request.POST.get("name", "").strip())
                said = "The name is changed."
            elif action == "publish":
                pages.publish(institute, owner, self._page_version())
                said = f"The page of {institute.name} is public. Its people were told."
            elif action == "send_back":
                pages.send_back(institute, owner, self._page_version(), reason)
                said = f"The page goes back to {institute.name}. They read your reason."
            elif action == "centre_set":
                services.mark_brand_centre(institute, owner)
                said = f"{institute.name} is Shreeji Tutorials' own centre."
            elif action == "centre_clear":
                services.clear_brand_centre(owner)
                said = "No institute is Shreeji Tutorials' own centre now."
            elif action == "head_link":
                said = self._make_head_link(institute, owner)
            else:
                raise Http404
        except services.Refused as error:
            messages.error(request, WHY_NOT.get(error.code, "That isn't possible now."))
        else:
            messages.success(request, said)
        return redirect("setu:institute", pk=institute.pk)

    def _page_version(self) -> int:
        version = self.request.POST.get("version", "")
        return int(version) if version.isdecimal() else -1

    def _make_head_link(self, institute: Institute, owner: User) -> str:
        if not institute.was_approved:
            raise services.Refused("not_open")
        roles = [Role.HEAD.value]
        _, token = services.invite(institute, owner, "New head", roles, from_owner=True)
        links = {**self.request.session.get("setu_head_links", {})}
        links[str(institute.pk)] = invite_url(token, "en")
        self.request.session["setu_head_links"] = links
        return "The link is ready. It is shown only now."


class PagePictureView(SetuPage):
    """A picture of the page the owner checks."""

    http_method_names = ["get", "head", "options"]

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        institute = get_object_or_404(Institute, pk=self.kwargs["pk"])
        rows = PagePicture.objects.of(institute)
        picture = get_object_or_404(rows, pk=self.kwargs["picture"])
        response = HttpResponse(bytes(picture.content), content_type="image/jpeg")
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class PaperView(SetuPage):
    """The paper itself: a photo opens, a PDF is only ever downloaded (research R6)."""

    http_method_names = ["get", "head", "options"]

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        institute = get_object_or_404(Institute, pk=self.kwargs["pk"])
        paper = Paper.objects.of(institute).first()
        if paper is None:
            raise Http404
        photo = paper.kind == Paper.Kind.PHOTO
        response = HttpResponse(bytes(paper.content), content_type=paper.kind)
        name = f"{institute.slug}.{'jpg' if photo else 'pdf'}"
        response["Content-Disposition"] = (
            f'{"inline" if photo else "attachment"}; filename="{name}"'
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response
