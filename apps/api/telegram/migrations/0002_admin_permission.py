# Slice 020: Settings → Telegram is for Super Admins and Admins.

from django.db import migrations

MANAGERS = ("Super Admin", "Admin")


def grant(apps, schema_editor):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    Group = apps.get_model("auth", "Group")
    content_type, _ = ContentType.objects.get_or_create(
        app_label="telegram", model="telegramsettings"
    )
    permission, _ = Permission.objects.get_or_create(
        content_type=content_type,
        codename="manage_telegram",
        defaults={"name": "Can manage the Telegram bot"},
    )
    for group in Group.objects.filter(name__in=MANAGERS):
        group.permissions.add(permission)


def revoke(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    Group = apps.get_model("auth", "Group")
    permissions = Permission.objects.filter(
        content_type__app_label="telegram", codename="manage_telegram"
    )
    for group in Group.objects.filter(name__in=MANAGERS):
        group.permissions.remove(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ("telegram", "0001_initial"),
        ("accounts", "0007_telegram_consent_and_verified_phone"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
