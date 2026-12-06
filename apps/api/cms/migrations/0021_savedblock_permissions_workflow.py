"""Saved blocks: role permissions and review (slice 018a, data-model.md, research R2).

Saved blocks are reviewed like pages: Content Editors create and submit, Reviewers and Admins
publish ("Review before publishing", cms.0002). Writers may only choose them in articles.
"""

from django.contrib.auth.management import create_permissions
from django.db import migrations

WORKFLOW = "Review before publishing"
PERMS = {
    "Admin": ["add", "change", "delete", "publish", "lock", "unlock", "view"],
    "Content Editor": ["add", "change", "view"],
    "Reviewer": ["change", "publish", "lock", "unlock", "view"],
    "Writer": ["view"],
}


def forwards(apps, schema_editor):
    config = apps.get_app_config("cms")
    config.models_module = True
    create_permissions(config, apps=apps, verbosity=0)

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    Workflow = apps.get_model("wagtailcore", "Workflow")
    WorkflowContentType = apps.get_model("wagtailcore", "WorkflowContentType")

    content_type = ContentType.objects.get(app_label="cms", model="savedblock")
    # Wagtail adds these after migrating (wagtail.snippets.models.create_extra_permissions)
    for action in ("publish", "lock", "unlock"):
        Permission.objects.get_or_create(
            content_type=content_type,
            codename=f"{action}_savedblock",
            defaults={"name": f"Can {action} saved block"},
        )
    for name, actions in PERMS.items():
        group, _ = Group.objects.get_or_create(name=name)
        group.permissions.add(
            *Permission.objects.filter(
                content_type=content_type,
                codename__in=[f"{action}_savedblock" for action in actions],
            )
        )
    workflow = Workflow.objects.filter(name=WORKFLOW, active=True).first()
    if workflow is not None:
        WorkflowContentType.objects.get_or_create(
            content_type=content_type, defaults={"workflow": workflow}
        )


class Migration(migrations.Migration):
    dependencies = [
        ("cms", "0020_saved_block"),
        ("blog", "0002_writer_role"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
