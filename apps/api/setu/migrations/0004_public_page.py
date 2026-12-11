# Slice 025, delivery B: the public page with the owner's check (specs/025-vidya-setu-students/data-model.md).

import importlib

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

first = importlib.import_module("setu.migrations.0002_students")
before = importlib.import_module("setu.migrations.0003_slips_and_papers")

ACTIONS = [
    *before.ACTIONS,
    ('page_sent', 'Public page sent for the check'),
    ('page_published', 'Public page published'),
    ('page_returned', 'Public page sent back'),
]


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('setu', '0003_slips_and_papers'),
    ]

    operations = [
        migrations.AlterField(
            model_name='record',
            name='action',
            field=models.CharField(choices=ACTIONS, max_length=20),
        ),
        migrations.CreateModel(
            name='PublicPage',
            fields=[
                ('id', first.key()),
                ('state', models.CharField(choices=[('draft', 'Not sent'), ('waiting', 'Waiting for the check'), ('live', 'Public'), ('returned', 'Sent back')], default='draft', max_length=10)),
                ('draft', models.JSONField(default=dict)),
                ('live', models.JSONField(blank=True, null=True)),
                ('version', models.PositiveIntegerField(default=0)),
                ('reason', models.CharField(blank=True, max_length=500)),
                ('sent_at', models.DateTimeField(blank=True, null=True)),
                ('checked_at', models.DateTimeField(blank=True, null=True)),
                ('checked_by', first.member(django.db.models.deletion.SET_NULL, blank=True, null=True)),
                ('institute', first.of_institute(models.OneToOneField)),
            ],
            options={'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='PagePicture',
            fields=[
                ('id', first.key()),
                ('kind', models.CharField(choices=[('logo', 'Logo'), ('picture', 'Picture')], max_length=10)),
                ('content', models.BinaryField()),
                ('width', models.PositiveIntegerField()),
                ('height', models.PositiveIntegerField()),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('institute', first.of_institute()),
            ],
            options={'ordering': ['pk'], 'abstract': False, 'default_permissions': ()},
        ),
    ]
