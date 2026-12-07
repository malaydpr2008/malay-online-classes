"""Hindi to update (slice 018c, research R5): Admins and Content Editors may see and mark it.

Super Admins hold it as superusers. Reviewers and Writers don't: the owner's design gives the list to
"Admins and Editors" (docs/05-information-architecture.md § Staff workspace).
"""

from django.db import migrations

CODENAME = "update_hindi"
NAME = "Can see and mark Hindi to update"
GROUPS = ["Admin", "Content Editor"]


def _permission(apps):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    content_type, _ = ContentType.objects.get_or_create(app_label="workspace", model="access")
    permission, _ = Permission.objects.get_or_create(
        content_type=content_type, codename=CODENAME, defaults={"name": NAME}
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
    dependencies = [("workspace", "0002_grant_roles")]

    operations = [
        migrations.AlterModelOptions(
            name="access",
            options={
                "default_permissions": (),
                "permissions": [
                    ("view_kpis", "Can see the dashboard's KPIs and the getting-started checklist"),
                    ("view_course_analytics", "Can see course analytics"),
                    ("view_learners", "Can look up learners"),
                    ("view_audit", "Can read the audit trail in the workspace"),
                    ("update_hindi", "Can see and mark Hindi to update"),
                ],
            },
        ),
        migrations.RunPython(grant, revoke),
    ]
