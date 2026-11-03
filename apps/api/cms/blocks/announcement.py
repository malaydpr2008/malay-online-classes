from wagtail import blocks

from .common import LibraryBlock, LinkBlock


class AnnouncementBlock(LibraryBlock):
    """#29 Announcement bar — page-level; the site-wide bar is the Announcement snippet."""

    api_component = "AnnouncementBlock"

    message = blocks.CharBlock(max_length=200)
    link = LinkBlock()
    level = blocks.ChoiceBlock(
        choices=[("info", "Info"), ("success", "Success"), ("urgent", "Urgent")], default="info"
    )
    dismissible = blocks.BooleanBlock(required=False, default=True)

    class Meta:
        icon = "warning"
        label = "Announcement bar"
