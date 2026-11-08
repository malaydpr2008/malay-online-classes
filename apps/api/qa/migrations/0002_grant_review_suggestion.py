"""Super Admin, Admin, Content Editor and Reviewer work the suggestion queue (contracts/permissions.md).

Question pages inherit the root page permissions granted in cms.0002.
"""

from django.db import migrations

GROUPS = ("Super Admin", "Admin", "Content Editor", "Reviewer")


def _permission(apps):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    content_type, _ = ContentType.objects.get_or_create(app_label="qa", model="questionsuggestion")
    permission, _ = Permission.objects.get_or_create(
        content_type=content_type,
        codename="review_suggestion",
        defaults={"name": "Can review suggested questions"},
    )
    return permission


def grant(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    permission = _permission(apps)
    for group in Group.objects.filter(name__in=GROUPS):
        group.permissions.add(permission)


def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    permission = _permission(apps)
    for group in Group.objects.filter(name__in=GROUPS):
        group.permissions.remove(permission)


class Migration(migrations.Migration):
    dependencies = [
        ("qa", "0001_initial"),
        ("cms", "0002_locales_permissions_workflow"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
