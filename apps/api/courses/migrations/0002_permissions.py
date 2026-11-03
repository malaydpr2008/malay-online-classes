"""Role → course snippet and redirect permissions (specs/003-course-catalog/contracts/permissions.md).

Course, chapter and lesson pages inherit the root page permissions granted in cms.0002.
Instructor-role users get nothing in this slice (clarification 2).
"""

from django.contrib.auth.management import create_permissions
from django.db import migrations

ADMIN, CONTENT_EDITOR, REVIEWER = "Admin", "Content Editor", "Reviewer"

MODEL_PERMS = {
    ADMIN: [
        "courses.add_subject", "courses.change_subject", "courses.delete_subject",
        "courses.add_tag", "courses.change_tag", "courses.delete_tag",
        "courses.add_instructor", "courses.change_instructor", "courses.delete_instructor",
        "courses.add_learningpath", "courses.change_learningpath", "courses.delete_learningpath",
        "courses.publish_learningpath",
        "wagtailredirects.add_redirect", "wagtailredirects.change_redirect",
        "wagtailredirects.delete_redirect",
    ],
    CONTENT_EDITOR: [
        "courses.add_subject", "courses.change_subject",
        "courses.add_tag", "courses.change_tag",
        "courses.add_instructor", "courses.change_instructor",
        "courses.add_learningpath", "courses.change_learningpath",
    ],
    REVIEWER: [
        "courses.change_subject", "courses.change_tag", "courses.change_instructor",
        "courses.change_learningpath", "courses.publish_learningpath",
    ],
}  # fmt: skip


def forwards(apps, schema_editor):
    for label in ("courses", "wagtailredirects"):
        config = apps.get_app_config(label)
        config.models_module = True
        create_permissions(config, apps=apps, verbosity=0)

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    # Wagtail adds snippet publish/lock permissions after migrate; the grant needs them now
    path_type = ContentType.objects.get_or_create(app_label="courses", model="learningpath")[0]
    for action in ("publish", "lock", "unlock"):
        Permission.objects.get_or_create(
            content_type=path_type,
            codename=f"{action}_learningpath",
            defaults={"name": f"Can {action} learning path"},
        )
    for name, perms in MODEL_PERMS.items():
        group = Group.objects.get_or_create(name=name)[0]
        for dotted in perms:
            app_label, codename = dotted.split(".")
            group.permissions.add(
                Permission.objects.get(content_type__app_label=app_label, codename=codename)
            )


class Migration(migrations.Migration):
    dependencies = [
        ("courses", "0001_initial"),
        ("cms", "0002_locales_permissions_workflow"),
        ("wagtailredirects", "0008_add_verbose_name_plural"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
