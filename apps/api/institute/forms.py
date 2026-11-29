"""Admin form for the partner institute: opening days as checkboxes (research R5)."""

from __future__ import annotations

from typing import Any

from django import forms
from wagtail.admin.forms import WagtailAdminModelForm

from .models import Weekday


class PartnerInstituteForm(WagtailAdminModelForm):
    open_days = forms.TypedMultipleChoiceField(
        choices=Weekday.choices,
        coerce=int,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Open days",
        help_text="Leave all unticked to show the opening times without days",
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if "open_days" in self.fields and self.instance.pk:
            self.initial["open_days"] = list(self.instance.open_days or [])

    def clean_open_days(self) -> list[int]:
        return sorted(set(self.cleaned_data.get("open_days") or []))
