"""Admin and Super Admin keep the partner institute's contact (slice 016, docs/04: site chrome)."""

from django.db import migrations

GROUPS = ("Super Admin", "Admin")
PERMISSIONS = {
    "add_partnerinstitute": "Can add partner institute",
    "change_partnerinstitute": "Can change partner institute",
    "delete_partnerinstitute": "Can delete partner institute",
    "view_partnerinstitute": "Can view partner institute",
}


def _permissions(apps):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    content_type, _ = ContentType.objects.get_or_create(
        app_label="institute", model="partnerinstitute"
    )
    return [
        Permission.objects.get_or_create(
            content_type=content_type, codename=codename, defaults={"name": name}
        )[0]
        for codename, name in PERMISSIONS.items()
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
        ("institute", "0001_initial"),
        ("accounts", "0003_seed_roles"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
