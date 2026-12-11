# Slice 026, delivery B: attendance (specs/026-vidya-setu-documents/data-model.md, research R5).
# As in 0002, PostgreSQL's own keys are the pairs (institute_id, x_id).

import importlib

import django.contrib.postgres.fields
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

first = importlib.import_module("setu.migrations.0002_students")

CASCADE = django.db.models.deletion.CASCADE
SET_NULL = django.db.models.deletion.SET_NULL
NOW = django.utils.timezone.now


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('setu', '0005_documents'),
    ]

    operations = [
        migrations.CreateModel(
            name='ClassDay',
            fields=[
                ('id', first.key()),
                ('day', models.DateField()),
                ('saved_at', models.DateTimeField(default=NOW)),
                ('batch', first.within('setu.batch', CASCADE)),
                ('institute', first.of_institute()),
                ('saved_by', first.member(SET_NULL, null=True)),
            ],
            options={'ordering': ['-day', 'pk'], 'abstract': False, 'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='Mark',
            fields=[
                ('id', first.key()),
                ('present', models.BooleanField()),
                ('class_day', first.within('setu.classday', CASCADE)),
                ('institute', first.of_institute()),
                ('student', first.within('setu.student', CASCADE)),
            ],
            options={'abstract': False, 'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='ClassDayLog',
            fields=[
                ('id', first.key()),
                ('absent', models.PositiveSmallIntegerField()),
                ('changed', django.contrib.postgres.fields.ArrayField(base_field=models.CharField(max_length=12), default=list, size=None)),
                ('created_at', models.DateTimeField(default=NOW)),
                ('by', first.member(SET_NULL, null=True)),
                ('class_day', first.within('setu.classday', CASCADE)),
                ('institute', first.of_institute()),
            ],
            options={'ordering': ['-created_at', '-pk'], 'default_permissions': ()},
        ),
        first.unique('classday', 'setu_classday_pair', 'institute', 'id'),
        first.unique('classday', 'setu_classday_once', 'batch', 'day'),
        first.unique('mark', 'setu_mark_once', 'class_day', 'student'),
        migrations.AddIndex(
            model_name='mark',
            index=models.Index(fields=['student', 'class_day'], name='setu_mark_student_idx'),
        ),
        first.pair_key('setu_classday', 'batch_id', 'setu_batch'),
        first.pair_key('setu_mark', 'class_day_id', 'setu_classday'),
        first.pair_key('setu_mark', 'student_id', 'setu_student'),
        first.pair_key('setu_classdaylog', 'class_day_id', 'setu_classday'),
    ]
