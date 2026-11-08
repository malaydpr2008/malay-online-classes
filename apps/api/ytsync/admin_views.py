"""The "YouTube sync" admin pages (R15, contracts/site-api.md). Admin screens are English."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib import messages
from django.http import HttpRequest, HttpResponse, HttpResponseBase
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import TemplateView
from wagtail.admin.views.generic.base import WagtailAdminTemplateMixin
from wagtail.admin.views.generic.permissions import PermissionCheckedMixin
from wagtail.permission_policies import ModelPermissionPolicy

from . import problems, services
from .client import configured
from .forms import LinkForm
from .models import ItemState, PlaylistLink, SyncedItem
from .services import SyncRuleError
from .sync import units_today

policy = ModelPermissionPolicy(PlaylistLink)
INDEX = "ytsync:index"


def key_status() -> str:
    if settings.YOUTUBE_FIXTURES:
        return "Recorded responses (no key needed)"
    if not settings.YOUTUBE_API_KEY:
        return "No YouTube key set"
    if any(p.kind == "key_rejected" for p in problems.global_open()):
        return "Key rejected"
    return "Key set"


class SyncAdminPage(PermissionCheckedMixin, WagtailAdminTemplateMixin, TemplateView):
    header_icon = "media"
    permission_policy = policy
    permission_required = "view"

    def get_breadcrumbs_items(self) -> list[dict[str, str]]:
        items = [*self.breadcrumbs_items, {"url": reverse(INDEX), "label": "YouTube sync"}]
        if self.page_title != "YouTube sync":
            items.append({"url": "", "label": self.get_page_title()})
        return items


class IndexView(SyncAdminPage):
    template_name = "ytsync/admin/index.html"
    page_title = "YouTube sync"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        links = list(
            PlaylistLink.objects.select_related("course", "chapter").order_by("title", "pk")
        )
        for link in links:
            link.open_problems = problems.open_for(link)  # type: ignore[attr-defined]
            link.where = services.where(link)  # type: ignore[attr-defined]
        context.update(
            links=links,
            units_today=units_today(),
            ceiling=settings.YOUTUBE_DAILY_UNIT_CEILING,
            key_status=key_status(),
            configured=configured(),
            global_problems=problems.global_open(),
            can_add=policy.user_has_permission(self.request.user, "add"),
            can_change=policy.user_has_permission(self.request.user, "change"),
        )
        return context


class LinkView(SyncAdminPage):
    template_name = "ytsync/admin/link.html"
    page_title = "Link a playlist"
    permission_required = "add"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.setdefault("form", LinkForm())
        context["configured"] = configured()
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        form = LinkForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                link = services.link(
                    user=request.user,
                    url=data["url"],
                    course=data.get("course"),
                    chapter=data.get("chapter"),
                    landing_chapter=data.get("landing_chapter"),
                )
            except SyncRuleError as error:
                form.add_error("url", str(error))
            else:
                messages.success(request, f"“{link}” linked. The first sync has started.")
                return redirect("ytsync:detail", link.pk)
        return self.render_to_response(self.get_context_data(form=form))


class DetailView(SyncAdminPage):
    template_name = "ytsync/admin/detail.html"

    def get_page_title(self) -> str:
        return str(self.link)

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        self.link = get_object_or_404(PlaylistLink, pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        items = list(self.link.items.select_related("lesson", "video").order_by("position"))
        open_by_item: dict[int, list[Any]] = {}
        for problem in problems.open_for(self.link):
            if problem.item_id:
                open_by_item.setdefault(problem.item_id, []).append(problem)
        for item in items:
            item.open_problems = open_by_item.get(item.pk, [])  # type: ignore[attr-defined]
        context.update(
            link=self.link,
            where=services.where(self.link),
            items=items,
            link_problems=[p for p in problems.open_for(self.link) if not p.item_id],
            runs=list(self.link.runs.select_related("triggered_by")[:20]),
            states=ItemState,
            can_change=policy.user_has_permission(self.request.user, "change"),
            can_delete=policy.user_has_permission(self.request.user, "delete"),
        )
        return context


class SyncNowView(SyncAdminPage):
    permission_required = "change"
    http_method_names = ["post"]

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        link = get_object_or_404(PlaylistLink, pk=kwargs["pk"])
        try:
            services.sync_now(link, user=request.user)
        except SyncRuleError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, f"Syncing “{link}”. Refresh in a few seconds.")
        return redirect("ytsync:detail", link.pk)


class UnlinkView(SyncAdminPage):
    template_name = "ytsync/admin/unlink.html"
    page_title = "Unlink playlist"
    permission_required = "delete"

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        self.link = get_object_or_404(PlaylistLink, pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.update(link=self.link, where=services.where(self.link),
                       lessons=self.link.items.exclude(lesson=None).count())  # fmt: skip
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        title = str(self.link)
        kept = services.unlink(self.link, user=request.user)
        messages.success(request, f"“{title}” unlinked. {kept} lessons stay on the website.")
        return redirect(INDEX)


class ItemActionView(SyncAdminPage):
    permission_required = "change"
    http_method_names = ["post"]
    action = ""

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        item = get_object_or_404(SyncedItem, pk=kwargs["pk"])
        try:
            if self.action == "keep":
                services.keep(item, user=request.user)
                messages.success(request, "The lesson is kept on the website and no longer synced.")
            else:
                services.bring_back(item, user=request.user)
                messages.success(request, "The lesson comes back as a draft at the next sync.")
        except SyncRuleError as error:
            messages.error(request, str(error))
        return redirect("ytsync:detail", item.link_id)
