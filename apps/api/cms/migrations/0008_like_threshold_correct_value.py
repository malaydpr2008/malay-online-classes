"""Slice 002 reserved `like_threshold` at 10; the rule is 25 (006 research R5). A site that chose
another value keeps it."""

from django.db import migrations


def correct(apps, schema_editor):
    apps.get_model("cms", "SiteSettings").objects.filter(like_threshold=10).update(like_threshold=25)


class Migration(migrations.Migration):
    dependencies = [("cms", "0007_site_engagement_settings")]

    operations = [migrations.RunPython(correct, migrations.RunPython.noop)]
