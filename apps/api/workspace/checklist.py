""" "Getting started" for an empty site (US3, research R8).

Every step is read from the site's data when the dashboard loads; nothing is ticked by hand.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from django.urls import NoReverseMatch, reverse

from . import preferences
from .models import VIEW_KPIS


@dataclass(frozen=True)
class Step:
    key: str
    label: str
    hint: str
    done: bool
    url: str
    optional: bool = False


def _snippet_url(model: Any) -> str:
    viewset: Any = getattr(model, "snippet_viewset")  # noqa: B009
    return reverse(viewset.get_url_name("list"))


def _safe(build: Callable[[], str]) -> str:
    try:
        return build()
    except NoReverseMatch:
        return reverse("wagtailadmin_home")


def _home() -> Any:
    from cms.models import HomePage

    return HomePage.objects.filter(locale__language_code="en").first()


def _donation_details() -> bool:
    from cms.models import SiteSettings

    settings = SiteSettings.objects.first()
    return bool(settings and settings.upi_vpa)


def _first_subject() -> bool:
    from courses.models import Subject

    return Subject.objects.exists()


def _first_course() -> bool:
    from courses.public import public_courses

    return public_courses().exists()


def _first_video() -> bool:
    from videos.models import Provider, Status, VideoAsset

    ready = VideoAsset.objects.filter(provider=Provider.SELF, status=Status.READY)
    youtube = VideoAsset.objects.filter(provider=Provider.YOUTUBE, youtube_available=True)
    return ready.exists() or youtube.exists()


def _playlist_linked() -> bool:
    from ytsync.models import PlaylistLink

    return PlaylistLink.objects.exists()


def _home_edited() -> bool:
    """A person saved the home page: set-up and seeds save it without a user."""
    home = _home()
    return bool(home and home.revisions.filter(user__isnull=False).exists())


def _second_staff_member() -> bool:
    from allauth.mfa.models import Authenticator
    from django.contrib.auth import get_user_model

    with_totp = Authenticator.objects.filter(type=Authenticator.Type.TOTP).values("user_id")
    staff = get_user_model().objects.filter(is_staff=True, is_active=True, pk__in=with_totp)
    return staff.count() >= 2


def _courses_url() -> str:
    from courses.public import courses_index

    index = courses_index()
    if index is None:
        return reverse("wagtailadmin_explore_root")
    return reverse("wagtailadmin_explore", args=[index.pk])


def _home_url() -> str:
    home = _home()
    if home is None:
        return reverse("wagtailadmin_explore_root")
    return reverse("wagtailadmin_pages:edit", args=[home.pk])


def steps() -> list[Step]:
    from courses.models import Subject
    from videos.models import VideoAsset

    return [
        Step(
            "donations",
            "Add your donation details",
            "Site settings → UPI ID, so the Donate page can take donations",
            _donation_details(),
            _safe(lambda: reverse("wagtailsettings:edit", args=["cms", "sitesettings"])),
        ),
        Step(
            "subject",
            "Create your first subject",
            "Courses are grouped by subject in the catalog",
            _first_subject(),
            _safe(lambda: _snippet_url(Subject)),
        ),
        Step(
            "video",
            "Add your first video",
            "Upload a file or add a YouTube video",
            _first_video(),
            _safe(lambda: _snippet_url(VideoAsset)),
        ),
        Step(
            "course",
            "Publish your first course",
            "A course appears on the website once it has a published chapter and lesson",
            _first_course(),
            _safe(_courses_url),
        ),
        Step(
            "home",
            "Make the home page yours",
            "Edit the headline and sections that set-up created",
            _home_edited(),
            _safe(_home_url),
        ),
        Step(
            "playlist",
            "Link a YouTube playlist",
            "New videos in the playlist become draft lessons by themselves",
            _playlist_linked(),
            _safe(lambda: reverse("ytsync:index")),
            optional=True,
        ),
        Step(
            "staff",
            "Add a second staff member with two-factor sign-in",
            "So the site never depends on one account",
            _second_staff_member(),
            _safe(lambda: reverse("admin:accounts_user_changelist")),
            optional=True,
        ),
    ]


def for_dashboard(request: Any) -> dict[str, Any]:
    """What the checklist panel shows: the steps, the one-time "all set" line, or nothing."""
    user = request.user
    if not user.has_perm(VIEW_KPIS):
        return {"show": ""}
    if request.GET.get("checklist") == "show":
        preferences.set_checklist(user, "")
    state = preferences.checklist_state(user)
    if state == preferences.DONE:
        return {"show": ""}
    found = steps()
    required = [step for step in found if not step.optional]
    if all(step.done for step in required):
        # shown once; after that the dashboard no longer mentions it
        preferences.set_checklist(user, preferences.DONE)
        return {"show": "all_set"}
    if state == preferences.DISMISSED:
        return {"show": "restore"}
    return {
        "show": "steps",
        "steps": found,
        "done": sum(1 for step in found if step.done),
        "total": len(found),
        "dismiss_id": preferences.CHECKLIST,
    }
