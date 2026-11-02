"""Seed the nine role groups (contracts/roles.md). Idempotent; never deletes groups.

Permissions are attached by the slices that introduce the related models.
"""

from django.db import migrations

ROLES = [
    "Super Admin",
    "Admin",
    "Content Editor",
    "Reviewer",
    "Instructor",
    "Front Desk",
    "Accountant",
    "Teacher",
    "Student",
]

ADMIN_PERMISSIONS = [
    ("accounts", "view_user"),
    ("accounts", "add_user"),
    ("accounts", "change_user"),
    ("auth", "view_group"),
    ("accounts", "view_authevent"),
    ("accounts", "view_consentrecord"),
]


def seed_roles(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    for name in ROLES:
        Group.objects.get_or_create(name=name)
    admin = Group.objects.get(name="Admin")
    for app_label, codename in ADMIN_PERMISSIONS:
        model = codename.split("_", 1)[1]
        content_type, _ = ContentType.objects.get_or_create(app_label=app_label, model=model)
        perm, _ = Permission.objects.get_or_create(
            content_type=content_type,
            codename=codename,
            defaults={"name": f"Can {codename.replace('_', ' ')}"},
        )
        admin.permissions.add(perm)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_slice1_accounts"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [migrations.RunPython(seed_roles, migrations.RunPython.noop)]
