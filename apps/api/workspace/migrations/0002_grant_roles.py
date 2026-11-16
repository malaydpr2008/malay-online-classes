"""Admin gets the four workspace permissions (specs/015-admin-workspace/contracts/workspace.md).

Super Admins are superusers (accounts.roles). Instructors get nothing here: they have no admin
access (slices 002/003, tested there). Course analytics is already scoped to an Instructor's own
courses (`workspace.scope`), so giving them `wagtailadmin.access_admin` and
`workspace.view_course_analytics` later is a grant, not a code change: the owner's decision.
"""

from django.db import migrations

WORKSPACE = {
    "view_kpis": "Can see the dashboard's KPIs and the getting-started checklist",
    "view_course_analytics": "Can see course analytics",
    "view_learners": "Can look up learners",
    "view_audit": "Can read the audit trail in the workspace",
}
GRANTS = {
    "Admin": [("workspace", "access", codename) for codename in WORKSPACE],
}
NAMES = dict(WORKSPACE)


def _permission(apps, app_label, model, codename):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    content_type, _ = ContentType.objects.get_or_create(app_label=app_label, model=model)
    permission, _ = Permission.objects.get_or_create(
        content_type=content_type, codename=codename, defaults={"name": NAMES[codename]}
    )
    return permission


def grant(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for name, wanted in GRANTS.items():
        for group in Group.objects.filter(name=name):
            group.permissions.add(*[_permission(apps, *item) for item in wanted])


def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for name, wanted in GRANTS.items():
        for group in Group.objects.filter(name=name):
            group.permissions.remove(*[_permission(apps, *item) for item in wanted])


class Migration(migrations.Migration):
    dependencies = [
        ("workspace", "0001_access"),
        ("accounts", "0003_seed_roles"),
        ("cms", "0002_locales_permissions_workflow"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
