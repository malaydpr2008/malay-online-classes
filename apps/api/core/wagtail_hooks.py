"""Admin hooks of the core app."""

from typing import Any

from wagtail import hooks

from .translations import on_admin_create


@hooks.register("after_create_snippet")
def copy_new_snippet(request: Any, instance: Any) -> None:
    """A new author, category, tag, subject, instructor, path or testimonial gets a copy (018b)."""
    on_admin_create(instance)
