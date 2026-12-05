from django.db import migrations, models

KINDS = [
    ("course", "Course"),
    ("lesson", "Lesson"),
    ("question", "Question"),
    ("path", "Learning path"),
    ("article", "Article"),
]


class Migration(migrations.Migration):
    dependencies = [
        ("search", "0002_searchterm_search_term_prefix"),
    ]

    operations = [
        migrations.AlterField(
            model_name="searchdocument",
            name="kind",
            field=models.CharField(choices=KINDS, max_length=16),
        ),
        migrations.AlterField(
            model_name="searchembedding",
            name="kind",
            field=models.CharField(choices=KINDS, max_length=16),
        ),
    ]
