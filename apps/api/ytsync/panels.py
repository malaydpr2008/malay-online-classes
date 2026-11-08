"""A panel on the lesson editor showing that YouTube manages the lesson (FR-016)."""

from __future__ import annotations

from typing import Any

from django.utils.html import format_html, format_html_join
from wagtail.admin.panels import Panel


class SyncedLessonPanel(Panel):
    class BoundPanel(Panel.BoundPanel):
        def is_shown(self) -> bool:
            from .services import is_synced

            return bool(self.instance.pk) and is_synced(self.instance.pk) is not None

        def render_html(self, parent_context: Any = None) -> str:
            from django.urls import reverse

            from .problems import open_for
            from .services import is_synced

            item = is_synced(self.instance.pk)
            if item is None:
                return ""
            problems = [p for p in open_for(item.link) if p.item_id == item.pk]
            notes = format_html_join(
                "", '<p class="help-block help-warning">{}{}</p>',
                ((p.get_kind_display(), f": {p.detail}" if p.detail else "") for p in problems),
            )  # fmt: skip
            return format_html(
                '<div class="help-block help-info" data-testid="synced-lesson">'
                '<p>Synced from the YouTube playlist <a href="{}">{}</a> ({}). YouTube owns the '
                "title, “About this video”, the poster and the order; edit them on YouTube.</p>"
                "</div>{}",
                reverse("ytsync:detail", args=[item.link_id]),
                str(item.link),
                item.get_state_display(),
                notes,
            )
