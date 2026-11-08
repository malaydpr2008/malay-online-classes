"""Super Admin, Admin, Content Editor and Reviewer manage YouTube playlist links (contracts/site-api.md)."""

from django.db import migrations

GROUPS = ("Super Admin", "Admin", "Content Editor", "Reviewer")
ACTIONS = ("view", "add", "change", "delete")


def _permissions(apps):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    content_type, _ = ContentType.objects.get_or_create(app_label="ytsync", model="playlistlink")
    return [
        Permission.objects.get_or_create(
            content_type=content_type,
            codename=f"{action}_playlistlink",
            defaults={"name": f"Can {action} YouTube playlist link"},
        )[0]
        for action in ACTIONS
    ]


def grant(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    permissions = _permissions(apps)
    for group in Group.objects.filter(name__in=GROUPS):
        group.permissions.add(*permissions)


def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    permissions = _permissions(apps)
    for group in Group.objects.filter(name__in=GROUPS):
        group.permissions.remove(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ("ytsync", "0001_initial"),
        ("cms", "0002_locales_permissions_workflow"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
