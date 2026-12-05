from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("sharing", "0002_grant_view_shareevent"),
    ]

    operations = [
        migrations.AlterField(
            model_name="shareevent",
            name="kind",
            field=models.CharField(
                choices=[
                    ("course", "Course"),
                    ("lesson", "Lesson"),
                    ("path", "Learning path"),
                    ("question", "Question"),
                    ("article", "Article"),
                ],
                max_length=12,
            ),
        ),
    ]
