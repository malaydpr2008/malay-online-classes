"""Document upload limits (003 research R13)."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from wagtail.documents.forms import BaseDocumentForm


class DocumentForm(BaseDocumentForm):
    def clean_file(self) -> Any:
        file = self.cleaned_data.get("file")
        if file is not None and getattr(file, "size", 0) > settings.COURSES_DOCUMENT_MAX_BYTES:
            limit = settings.COURSES_DOCUMENT_MAX_BYTES // (1024 * 1024)
            raise ValidationError(f"Files can be at most {limit} MB.")
        return file
