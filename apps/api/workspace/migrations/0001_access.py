from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies: list[tuple[str, str]] = []

    operations = [
        migrations.CreateModel(
            name="Access",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
            ],
            options={
                "permissions": [
                    ("view_kpis", "Can see the dashboard's KPIs and the getting-started checklist"),
                    ("view_course_analytics", "Can see course analytics"),
                    ("view_learners", "Can look up learners"),
                    ("view_audit", "Can read the audit trail in the workspace"),
                ],
                "default_permissions": (),
            },
        ),
    ]
