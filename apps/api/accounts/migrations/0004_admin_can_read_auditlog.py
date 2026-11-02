"""FR-018: Admins can read the model-change audit trail (auditlog LogEntry), not only AuthEvent."""

from django.db import migrations


def grant(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    content_type, _ = ContentType.objects.get_or_create(app_label="auditlog", model="logentry")
    perm, _ = Permission.objects.get_or_create(
        content_type=content_type,
        codename="view_logentry",
        defaults={"name": "Can view log entry"},
    )
    Group.objects.get(name="Admin").permissions.add(perm)


def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    perm = Permission.objects.filter(
        content_type__app_label="auditlog", codename="view_logentry"
    ).first()
    if perm:
        Group.objects.get(name="Admin").permissions.remove(perm)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_seed_roles"),
        ("auditlog", "0001_initial"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
