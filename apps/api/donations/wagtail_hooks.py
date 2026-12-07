"""“Donations” in /cms-admin/ (slice 009 US4, research R9, contracts/permissions.md).

Admins and Super Admins (the staff 2FA policy guards the admin) list and filter reports, correct an
amount, and use the bulk actions: Mark verified, Approve for wall, Remove from wall. Donor text is
read-only. Every change is audit-logged; the rules live in `donations.services`.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import django_filters  # type: ignore[import-untyped]
from django import forms
from django.db.models import Q, QuerySet
from django.urls import reverse
from django.utils.text import Truncator
from wagtail import hooks
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.panels import FieldPanel, ObjectList
from wagtail.admin.ui.tables import Column, DateColumn
from wagtail.permission_policies import ModelPermissionPolicy
from wagtail.snippets.bulk_actions.snippet_bulk_action import SnippetBulkAction
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from workspace import attention

from . import services
from .models import MAX_PAISE, MIN_PAISE, DonationIntent

PERMISSION = "donations.review_donationintent"


class DonationPolicy(ModelPermissionPolicy):
    """Reports come only from Donors: nobody adds them in the admin, not even a Super Admin."""

    def user_has_permission(self, user: Any, action: str) -> bool:
        return action != "add" and super().user_has_permission(user, action)

    def user_has_any_permission(self, user: Any, actions: Any) -> bool:
        return any(self.user_has_permission(user, action) for action in actions)


def indian_grouping(number: int) -> str:
    """1000000 → "10,00,000" (lakh and crore grouping, like the website)."""
    digits = str(number)
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    pairs: list[str] = []
    while len(head) > 2:
        head, pair = head[:-2], head[-2:]
        pairs.insert(0, pair)
    return ",".join([head, *pairs, tail])


def rupees(paise: int | None) -> str:
    if paise is None:
        return "—"
    whole, fraction = divmod(paise, 100)
    return f"₹{indian_grouping(whole)}" + (f".{fraction:02d}" if fraction else "")


def wall_status(intent: DonationIntent) -> str:
    if intent.on_wall:
        return "On the wall"
    if intent.can_go_on_wall:
        return "Waiting for approval"
    return "Asked to be shown, no name" if intent.show_on_wall else "Not asked"


class DonationFilterSet(WagtailFilterSet):
    status = django_filters.ChoiceFilter(
        label="Show",
        method="filter_status",
        empty_label="All reports",
        choices=[
            ("unverified", "Not verified"),
            ("verified", "Verified"),
            ("waiting", "Waiting for wall approval"),
            ("on_wall", "On the wall"),
            ("flagged", "Flagged (link or listed word)"),
        ],
    )

    class Meta:
        model = DonationIntent
        fields: list[str] = []

    def filter_status(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        named = Q(show_on_wall=True) & ~Q(name="")
        return {
            "unverified": queryset.filter(verified_at__isnull=True),
            "verified": queryset.filter(verified_at__isnull=False),
            "waiting": queryset.filter(named, wall_approved_at__isnull=True),
            "on_wall": queryset.filter(named, wall_approved_at__isnull=False),
            "flagged": queryset.filter(flagged=True),
        }.get(value, queryset)


class DonationIntentForm(WagtailAdminModelForm):
    """The amount in rupees (stored as paise); the Donor's own words can't be edited."""

    amount_rupees = forms.DecimalField(
        label="Amount (₹)",
        required=False,
        min_value=Decimal(MIN_PAISE) / 100,
        max_value=Decimal(MAX_PAISE) / 100,
        decimal_places=2,
        help_text="Correct it after checking the bank statement. Empty: not known.",
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        paise = self.instance.amount_paise
        self.initial["amount_rupees"] = None if paise is None else Decimal(paise) / 100

    def save(self, commit: bool = True) -> Any:
        amount = self.cleaned_data.get("amount_rupees")
        self.instance.amount_paise = None if amount is None else int(amount * 100)
        return super().save(commit=commit)


class DonationsViewSet(SnippetViewSet):
    model = DonationIntent
    icon = "pick"
    menu_label = "Donations"
    menu_order = 280
    add_to_admin_menu = True
    filterset_class = DonationFilterSet
    search_fields = ["name", "message"]  # slice 018c: every list searches
    search_backend_name = None  # a plain database filter: the model is not in the search index
    copy_view_enabled = False
    inspect_view_enabled = False
    list_per_page = 50
    ordering = ["-created_at"]
    edit_handler = ObjectList(
        [
            FieldPanel("amount_rupees"),
            FieldPanel("name", read_only=True),
            FieldPanel("message", read_only=True),
            FieldPanel("show_on_wall", read_only=True),
            FieldPanel("utm_source", read_only=True),
            FieldPanel("utm_campaign", read_only=True),
        ],
        base_form_class=DonationIntentForm,
    )

    list_display = [
        DateColumn("created_at", label="Reported"),
        Column("amount", label="Amount", accessor=lambda i: rupees(i.amount_paise)),
        Column("name", label="Name", accessor=lambda i: i.name or "—"),
        Column("message", label="Message", accessor=lambda i: Truncator(i.message).chars(120)),
        Column("wall", label="Wall", accessor=wall_status),
        Column("flagged", label="Flagged", accessor=lambda i: "Yes" if i.flagged else ""),
        Column("verified", label="Verified", accessor=lambda i: "Yes" if i.verified_at else ""),
    ]

    @property
    def permission_policy(self) -> DonationPolicy:
        return DonationPolicy(self.model)


class DonationBulkAction(SnippetBulkAction):
    template_name = "donations/bulk_confirm.html"
    models = [DonationIntent]

    def check_perm(self, obj: Any) -> bool:
        return bool(self.request.user.has_perm(PERMISSION))

    def object_context(self, snippet: Any) -> dict[str, Any]:
        viewset: Any = getattr(DonationIntent, "snippet_viewset")  # noqa: B009
        return {"item": snippet, "edit_url": reverse(viewset.get_url_name("list"))}

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return {**super().get_context_data(**kwargs), "verb": self.display_name}


class VerifyBulkAction(DonationBulkAction):
    display_name = "Mark verified"
    action_type = "verify"
    aria_label = "Mark the selected reports verified"
    action_priority = 10
    classes = {"button-secondary"}

    @classmethod
    def execute_action(cls, objects: Any, user: Any = None, **kwargs: Any) -> tuple[int, int]:
        actor = kwargs["self"].request.user
        for item in objects:
            services.verify(item.pk, actor)
        return len(objects), 0

    def get_success_message(self, num_parent_objects: int, num_child_objects: int) -> str:
        return f"Marked {num_parent_objects} verified."


class ApproveForWallBulkAction(DonationBulkAction):
    display_name = "Approve for wall"
    action_type = "approve_wall"
    aria_label = "Show the selected reports on the supporters wall"
    action_priority = 20
    classes = {"button-secondary"}

    @classmethod
    def execute_action(cls, objects: Any, user: Any = None, **kwargs: Any) -> tuple[int, int]:
        actor = kwargs["self"].request.user
        done = 0
        for item in objects:
            try:
                services.approve_for_wall(item.pk, actor)
                done += 1
            except services.NotEligibleForWall:
                pass
        return done, len(objects) - done

    def get_success_message(self, num_parent_objects: int, num_child_objects: int) -> str:
        skipped = (
            f" {num_child_objects} skipped: the donor didn't ask to be shown or gave no name."
            if num_child_objects
            else ""
        )
        return f"Approved {num_parent_objects} for the wall.{skipped}"


class RemoveFromWallBulkAction(DonationBulkAction):
    display_name = "Remove from wall"
    action_type = "remove_wall"
    aria_label = "Remove the selected reports from the supporters wall"
    action_priority = 30
    classes = {"serious"}

    @classmethod
    def execute_action(cls, objects: Any, user: Any = None, **kwargs: Any) -> tuple[int, int]:
        actor = kwargs["self"].request.user
        for item in objects:
            services.remove_from_wall(item.pk, actor)
        return len(objects), 0

    def get_success_message(self, num_parent_objects: int, num_child_objects: int) -> str:
        return f"Removed {num_parent_objects} from the wall."


register_snippet(DonationsViewSet)
hooks.register("register_bulk_action", VerifyBulkAction)
hooks.register("register_bulk_action", ApproveForWallBulkAction)
hooks.register("register_bulk_action", RemoveFromWallBulkAction)


def _unverified_url() -> str:
    viewset: Any = getattr(DonationIntent, "snippet_viewset")  # noqa: B009
    return reverse(viewset.get_url_name("list")) + "?status=unverified"


attention.register(
    key="donations",
    label="Donation reports to verify",
    icon="pick",
    order=30,
    count=lambda user: DonationIntent.objects.filter(verified_at__isnull=True).count(),
    allowed=lambda user: bool(user.is_active and user.has_perm(PERMISSION)),
    url=_unverified_url,
)
