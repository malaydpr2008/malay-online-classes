"""Role → video library permissions (specs/004-video-pipeline/contracts/permissions.md).

Admin: everything; Content Editor: view/add/change; Reviewer: view. Instructor-role users get nothing
yet ("CRU own" is deferred). Super Admins are superusers (accounts.roles).
"""

from django.contrib.auth.management import create_permissions
from django.db import migrations

MODEL_PERMS = {
    "Admin": ["view", "add", "change", "delete"],
    "Content Editor": ["view", "add", "change"],
    "Reviewer": ["view"],
}


def forwards(apps, schema_editor):
    config = apps.get_app_config("videos")
    config.models_module = True
    create_permissions(config, apps=apps, verbosity=0)
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for name, actions in MODEL_PERMS.items():
        group = Group.objects.get_or_create(name=name)[0]
        for action in actions:
            group.permissions.add(
                Permission.objects.get(
                    content_type__app_label="videos", codename=f"{action}_videoasset"
                )
            )


class Migration(migrations.Migration):
    dependencies = [
        ("videos", "0001_initial"),
        ("cms", "0002_locales_permissions_workflow"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
