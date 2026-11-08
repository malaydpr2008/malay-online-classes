from __future__ import annotations

from typing import Any

from django import forms

from courses.models import ChapterPage, CoursePage, Format


def _series() -> Any:
    return CoursePage.objects.filter(format=Format.SERIES, locale__language_code="en").order_by(
        "title"
    )


class ChapterChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj: ChapterPage) -> str:
        return f"{obj.get_parent().title} → {obj.title}"


class LinkForm(forms.Form):
    url = forms.CharField(
        label="Playlist link",
        max_length=300,
        help_text="youtube.com/playlist?list=… (public or unlisted)",
        widget=forms.TextInput(attrs={"placeholder": "https://www.youtube.com/playlist?list=…"}),
    )
    course = forms.ModelChoiceField(
        queryset=CoursePage.objects.none(), required=False, label="Whole course",
        help_text="New videos go to the landing chapter; editors can move lessons later",
    )  # fmt: skip
    landing_chapter = ChapterChoice(
        queryset=ChapterPage.objects.none(), required=False, label="Landing chapter",
        help_text="Course links only. Empty: the course's first chapter",
    )  # fmt: skip
    chapter = ChapterChoice(
        queryset=ChapterPage.objects.none(), required=False, label="…or one chapter",
    )  # fmt: skip

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        series = _series()
        paths = {course.path for course in series}
        steplen = ChapterPage.steplen
        ids = [
            pk
            for pk, path in ChapterPage.objects.filter(locale__language_code="en").values_list(
                "pk", "path"
            )
            if path[:-steplen] in paths
        ]
        chapters = ChapterPage.objects.filter(pk__in=ids).order_by("path")
        self.fields["course"].queryset = series  # type: ignore[attr-defined]
        self.fields["chapter"].queryset = chapters  # type: ignore[attr-defined]
        self.fields["landing_chapter"].queryset = chapters  # type: ignore[attr-defined]

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean() or {}
        if bool(cleaned.get("course")) == bool(cleaned.get("chapter")):
            raise forms.ValidationError("Choose either a whole course or one chapter.")
        if cleaned.get("chapter") and cleaned.get("landing_chapter"):
            self.add_error("landing_chapter", "A landing chapter is only for whole-course links.")
        return cleaned
