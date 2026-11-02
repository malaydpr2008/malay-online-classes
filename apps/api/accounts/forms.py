from __future__ import annotations

from django import forms
from django.http import HttpRequest
from django.utils.translation import get_language

from .models import User


class SignupForm(forms.Form):
    """Extra sign-up fields (allauth ACCOUNT_SIGNUP_FORM_CLASS): name + terms acceptance."""

    full_name = forms.CharField(max_length=150, strip=True)
    accept_terms = forms.BooleanField(required=True)

    def signup(self, request: HttpRequest, user: User) -> None:
        user.full_name = self.cleaned_data["full_name"]
        user.preferred_language = "hi" if (get_language() or "").startswith("hi") else "en"
        user.save(update_fields=["full_name", "preferred_language"])
