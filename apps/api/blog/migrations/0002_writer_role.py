"""The Writer role and blog permissions (data-model.md § Groups, research R5).

Page permissions on the blog pages are set by `blog.content.ensure_blog_pages()` (the pages don't
exist yet when this runs). Articles use the site-wide "Review before publishing" workflow on the root
page (cms.0002): Writers and Content Editors submit; Reviewers and Admins approve.
"""

from django.contrib.auth.management import create_permissions
from django.db import migrations

WRITER = "Writer"
SUPER_ADMIN, ADMIN, CONTENT_EDITOR, REVIEWER = "Super Admin", "Admin", "Content Editor", "Reviewer"

MODEL_PERMS = {
    WRITER: [
        "wagtailadmin.access_admin",
        "blog.view_blogcategory",
        "blog.view_author",
        "courses.view_tag",
        "videos.view_videoasset",
        "wagtail_localize.submit_translation",
    ],
    CONTENT_EDITOR: [
        "blog.add_blogcategory", "blog.change_blogcategory", "blog.view_blogcategory",
        "blog.add_author", "blog.change_author", "blog.view_author",
        "blog.feature_article",
    ],
    REVIEWER: ["blog.view_blogcategory", "blog.view_author", "blog.feature_article"],
    ADMIN: [
        "blog.add_blogcategory", "blog.change_blogcategory", "blog.delete_blogcategory",
        "blog.view_blogcategory", "blog.add_author", "blog.change_author", "blog.delete_author",
        "blog.view_author", "blog.feature_article",
    ],
}  # fmt: skip


def _perm(apps, dotted):
    Permission = apps.get_model("auth", "Permission")
    app_label, codename = dotted.split(".")
    return Permission.objects.get(content_type__app_label=app_label, codename=codename)


def forwards(apps, schema_editor):
    for label in ("blog", "courses", "videos", "wagtailimages", "wagtaildocs"):
        config = apps.get_app_config(label)
        config.models_module = True
        create_permissions(config, apps=apps, verbosity=0)

    Group = apps.get_model("auth", "Group")
    Collection = apps.get_model("wagtailcore", "Collection")
    GroupCollectionPermission = apps.get_model("wagtailcore", "GroupCollectionPermission")

    groups = {name: Group.objects.get_or_create(name=name)[0] for name in MODEL_PERMS}
    for name, perms in MODEL_PERMS.items():
        groups[name].permissions.add(*[_perm(apps, dotted) for dotted in perms])

    # Writers upload into "Blog" and choose from every collection
    root = Collection.objects.get(depth=1)
    blog = Collection.objects.filter(name="Blog", depth=2).first()
    if blog is None:  # historical models have no treebeard API: append the child by hand
        last = Collection.objects.filter(depth=2).order_by("-path").first()
        step = int(last.path[-4:], 36) + 1 if last else 1
        path = root.path + _base36(step).rjust(4, "0")
        blog = Collection.objects.create(name="Blog", path=path, depth=2, numchild=0)
        root.numchild = Collection.objects.filter(depth=2).count()
        root.save(update_fields=["numchild"])
    writer = groups[WRITER]
    for app_label, model in (("wagtailimages", "image"), ("wagtaildocs", "document")):
        GroupCollectionPermission.objects.get_or_create(
            group=writer, collection=root, permission=_perm(apps, f"{app_label}.choose_{model}")
        )
        for action in ("add", "choose"):
            GroupCollectionPermission.objects.get_or_create(
                group=writer, collection=blog, permission=_perm(apps, f"{app_label}.{action}_{model}")
            )


def _base36(number):
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out = ""
    while number:
        number, rest = divmod(number, 36)
        out = digits[rest] + out
    return out or "0"


class Migration(migrations.Migration):
    dependencies = [
        ("blog", "0001_initial"),
        ("cms", "0002_locales_permissions_workflow"),
        ("courses", "0001_initial"),
        ("videos", "0001_initial"),
        ("wagtail_localize", "0016_rename_page_revision_translationlog_revision"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
