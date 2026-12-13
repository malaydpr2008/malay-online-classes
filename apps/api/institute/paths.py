"""Addresses under the Shreeji Tutorials page (slice 026c US4): its CMS children share
`/institute/…` with the institute service, so each side asks the other before it takes a name."""

from __future__ import annotations

from wagtail.models import Page


def child_slugs() -> frozenset[str]:
    """Slugs of the pages under every `InstitutePage`, in both languages, live or draft."""
    from .models import InstitutePage

    parents = InstitutePage.objects.all()
    slugs: set[str] = set()
    for parent in parents:
        slugs.update(Page.objects.child_of(parent).values_list("slug", flat=True))
    return frozenset(slug.lower() for slug in slugs)
