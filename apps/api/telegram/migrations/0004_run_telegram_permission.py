# Slice 021: the Telegram menu (chats, posts, join requests) is for Super Admins and Admins (O9).

from django.db import migrations

MANAGERS = ("Super Admin", "Admin")


def grant(apps, schema_editor):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    Group = apps.get_model("auth", "Group")
    content_type, _ = ContentType.objects.get_or_create(app_label="telegram", model="chat")
    permission, _ = Permission.objects.get_or_create(
        content_type=content_type,
        codename="run_telegram",
        defaults={"name": "Can run Telegram chats and posts"},
    )
    for group in Group.objects.filter(name__in=MANAGERS):
        group.permissions.add(permission)


def revoke(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    Group = apps.get_model("auth", "Group")
    permissions = Permission.objects.filter(
        content_type__app_label="telegram", codename="run_telegram"
    )
    for group in Group.objects.filter(name__in=MANAGERS):
        group.permissions.remove(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ("telegram", "0003_chats_and_posts"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
