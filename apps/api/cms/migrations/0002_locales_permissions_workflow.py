"""Hindi locale, role → CMS permissions, moderation workflow (contracts/permissions.md, research R11)."""

from django.contrib.auth.management import create_permissions
from django.db import migrations

SUPER_ADMIN, ADMIN, CONTENT_EDITOR, REVIEWER = "Super Admin", "Admin", "Content Editor", "Reviewer"
CMS_ROLES = [SUPER_ADMIN, ADMIN, CONTENT_EDITOR, REVIEWER]

PAGE_PERMS = {
    ADMIN: ["add_page", "change_page", "publish_page", "bulk_delete_page", "lock_page", "unlock_page"],
    CONTENT_EDITOR: ["add_page", "change_page"],
    REVIEWER: ["change_page", "publish_page", "lock_page", "unlock_page"],
}
COLLECTION_PERMS = {
    ADMIN: ["add", "change", "choose", "delete"],
    CONTENT_EDITOR: ["add", "change", "choose"],
    REVIEWER: ["choose"],
}
MODEL_PERMS = {
    ADMIN: [
        "cms.add_testimonial", "cms.change_testimonial", "cms.delete_testimonial",
        "cms.add_navigationmenu", "cms.change_navigationmenu", "cms.delete_navigationmenu",
        "cms.add_footer", "cms.change_footer", "cms.delete_footer",
        "cms.add_announcement", "cms.change_announcement", "cms.delete_announcement",
        "cms.change_sitesettings", "wagtail_localize.submit_translation",
    ],
    CONTENT_EDITOR: ["cms.add_testimonial", "cms.change_testimonial", "wagtail_localize.submit_translation"],
    REVIEWER: ["cms.change_testimonial"],
}  # fmt: skip


def _perm(apps, dotted):
    Permission = apps.get_model("auth", "Permission")
    app_label, codename = dotted.split(".")
    return Permission.objects.get(content_type__app_label=app_label, codename=codename)


def forwards(apps, schema_editor):
    # permissions of apps migrated in this run don't exist until post_migrate: create them now
    for label in ("wagtailcore", "wagtailadmin", "wagtailimages", "wagtaildocs", "cms"):
        config = apps.get_app_config(label)
        config.models_module = True
        create_permissions(config, apps=apps, verbosity=0)

    Group = apps.get_model("auth", "Group")
    Locale = apps.get_model("wagtailcore", "Locale")
    Page = apps.get_model("wagtailcore", "Page")
    Collection = apps.get_model("wagtailcore", "Collection")
    GroupPagePermission = apps.get_model("wagtailcore", "GroupPagePermission")
    GroupCollectionPermission = apps.get_model("wagtailcore", "GroupCollectionPermission")
    GroupApprovalTask = apps.get_model("wagtailcore", "GroupApprovalTask")
    Workflow = apps.get_model("wagtailcore", "Workflow")
    WorkflowTask = apps.get_model("wagtailcore", "WorkflowTask")
    WorkflowPage = apps.get_model("wagtailcore", "WorkflowPage")
    ContentType = apps.get_model("contenttypes", "ContentType")

    Locale.objects.get_or_create(language_code="en")
    Locale.objects.get_or_create(language_code="hi")

    groups = {name: Group.objects.get_or_create(name=name)[0] for name in CMS_ROLES}
    access_admin = _perm(apps, "wagtailadmin.access_admin")
    for name in CMS_ROLES:
        groups[name].permissions.add(access_admin)
    for name, perms in MODEL_PERMS.items():
        groups[name].permissions.add(*[_perm(apps, dotted) for dotted in perms])

    root = Page.objects.get(depth=1)
    for name, codenames in PAGE_PERMS.items():
        for codename in codenames:
            GroupPagePermission.objects.get_or_create(
                group=groups[name], page=root, permission=_perm(apps, f"wagtailcore.{codename}")
            )

    root_collection = Collection.objects.get(depth=1)
    for name, actions in COLLECTION_PERMS.items():
        for action in actions:
            for app_label, model in (("wagtailimages", "image"), ("wagtaildocs", "document")):
                GroupCollectionPermission.objects.get_or_create(
                    group=groups[name],
                    collection=root_collection,
                    permission=_perm(apps, f"{app_label}.{action}_{model}"),
                )

    # moderation: Content Editors submit; Reviewers and Admins approve (FR-003)
    task_type = ContentType.objects.get_or_create(app_label="wagtailcore", model="groupapprovaltask")[0]
    task = GroupApprovalTask.objects.filter(groups__name="Moderators").first()
    if task is None:
        task = GroupApprovalTask.objects.create(name="Review", content_type=task_type, active=True)
    task.name = "Review"
    task.save()
    task.groups.set([groups[REVIEWER], groups[ADMIN]])
    workflow = Workflow.objects.filter(workflow_tasks__task=task).first()
    if workflow is None:
        workflow = Workflow.objects.create(name="Review before publishing", active=True)
        WorkflowTask.objects.create(workflow=workflow, task=task, sort_order=0)
    workflow.name = "Review before publishing"
    workflow.save()
    WorkflowPage.objects.update_or_create(page=root, defaults={"workflow": workflow})

    # Wagtail's demo groups would count as staff roles (accounts.roles.holds_staff_role)
    Group.objects.filter(name__in=["Editors", "Moderators"], user__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("cms", "0001_initial"),
        ("accounts", "0004_admin_can_read_auditlog"),
        ("wagtailcore", "0098_apitoken"),
        ("wagtailadmin", "0006_formstate"),
        ("wagtailimages", "0027_image_description"),
        ("wagtaildocs", "0014_alter_document_file_size"),
        ("wagtail_localize", "0016_rename_page_revision_translationlog_revision"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
