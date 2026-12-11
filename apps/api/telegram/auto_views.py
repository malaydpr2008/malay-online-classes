"""Telegram → Automatic posts (slice 023 US3): what the bot does with each kind of new page, and
the language of each chat."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.db import transaction
from django.http import Http404, HttpRequest, HttpResponseBase, QueryDict
from django.shortcuts import redirect
from django.utils import timezone

from . import auto, posts
from .models import LANGUAGES, AutoRule, Chat, Post, Source
from .staff import snippet_url
from .workspace_views import TelegramPage

Mode = AutoRule.Mode
ABOUT = {
    Source.COURSE: "A course or masterclass that is on the website for the first time.",
    Source.ARTICLE: "A blog article that is published for the first time.",
    Source.QUESTION: "A question with its video answer.",
    Source.LESSONS: "Lessons added to a course that was already there: one post a day per course.",
}
BY_ITSELF = {Source.LESSONS: "at 7 pm"}


class AutomaticPage(TelegramPage):
    template_name = "telegram/automatic.html"
    page_title = "Automatic posts"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        available = posts.available_targets()
        context.update(
            rows=[self._row(rule, available) for rule in auto.rules()],
            chats=Chat.objects.in_use(),
            languages=LANGUAGES,
            waiting=auto.waiting().count(),
            waiting_url=f"{snippet_url(Post, 'list')}?status=auto",
        )
        return context

    def _row(self, rule: AutoRule, available: list[posts.Target]) -> dict[str, Any]:
        kind = Source(rule.kind)
        when = BY_ITSELF.get(kind, "10 minutes after it is published")
        return {
            "rule": rule,
            "about": ABOUT[kind],
            "modes": [
                (value, f"{label}, {when}" if value == Mode.SEND else label)
                for value, label in Mode.choices
            ],
            "targets": [
                (
                    target,
                    target.topic is None if rule.targets is None else target.key in rule.targets,
                )
                for target in available
            ],
        }

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        action = request.POST.get("action", "")
        if action not in ("rules", "languages"):
            raise Http404
        try:
            said = _save_rules(request.POST) if action == "rules" else _save_languages(request.POST)
        except posts.NotNow as error:
            messages.error(request, str(error))
        else:
            messages.success(request, said)
        return redirect("telegram:automatic")


@transaction.atomic
def _save_rules(data: QueryDict) -> str:
    known = [target.key for target in posts.available_targets()]
    usual = [target.key for target in posts.available_targets() if target.topic is None]
    auto.rules()
    for rule in AutoRule.objects.select_for_update():
        mode = data.get(f"mode_{rule.kind}", "")
        if mode not in Mode.values:
            raise Http404
        chosen = [key for key in data.getlist(f"targets_{rule.kind}") if key in known]
        if mode == Mode.SEND and not chosen:
            raise posts.NotNow(f"{rule.get_kind_display()}: tick at least one chat. Nothing saved.")
        if rule.mode == Mode.OFF and mode != Mode.OFF:
            rule.since = timezone.now()  # what was published meanwhile isn't news
        # every chat ticked stays "every chat": one added later is in it too
        rule.mode, rule.targets = mode, None if chosen == usual else chosen
        rule.save()
    return "Saved."


@transaction.atomic
def _save_languages(data: QueryDict) -> str:
    for chat in Chat.objects.in_use().select_for_update():
        language = data.get(f"language_{chat.pk}", chat.language)
        if language in dict(LANGUAGES) and language != chat.language:
            chat.language = language
            chat.save(update_fields=["language"])
    return "Saved."
