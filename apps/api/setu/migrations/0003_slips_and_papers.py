# Slice 025: joining slips, photos and papers of students (specs/025-vidya-setu-students/data-model.md).
# As in 0002, PostgreSQL's own key is the pair (institute_id, student_id).

import importlib

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

before = importlib.import_module("setu.migrations.0002_students")

ACTIONS = [*before.ACTIONS, ('students_downloaded', 'Student list downloaded')]
LOG = [
    *before.LOG[:4],
    ('paper_added', 'Paper added'),
    ('paper_removed', 'Paper removed'),
    ('slip', 'Joining slip made'),
    *before.LOG[4:],
]


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('setu', '0002_students'),
    ]

    operations = [
        migrations.AlterField(
            model_name='record',
            name='action',
            field=models.CharField(choices=ACTIONS, max_length=20),
        ),
        migrations.AlterField(
            model_name='studentlog',
            name='action',
            field=models.CharField(choices=LOG, max_length=20),
        ),
        migrations.CreateModel(
            name='JoinCode',
            fields=[
                ('id', before.key()),
                ('digest', models.CharField(max_length=64, unique=True)),
                ('expires_at', models.DateTimeField()),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('institute', before.of_institute()),
                ('made_by', before.member(django.db.models.deletion.SET_NULL, null=True)),
                ('student', before.within('setu.student', django.db.models.deletion.CASCADE)),
            ],
            options={'abstract': False, 'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='StudentPaper',
            fields=[
                ('id', before.key()),
                ('kind', models.CharField(choices=[('photo', 'Photo of the student'), ('paper', 'Paper')], max_length=10)),
                ('name', models.CharField(blank=True, max_length=80)),
                ('content', models.BinaryField()),
                ('type', models.CharField(max_length=20)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('institute', before.of_institute()),
                ('student', before.within('setu.student', django.db.models.deletion.CASCADE)),
            ],
            options={'ordering': ['created_at', 'pk'], 'abstract': False, 'default_permissions': ()},
        ),
        before.unique('joincode', 'setu_one_slip', 'student'),
        before.unique('studentpaper', 'setu_one_photo', 'student', condition=models.Q(('kind', 'photo'))),
        before.pair_key('setu_joincode', 'student_id', 'setu_student'),
        before.pair_key('setu_studentpaper', 'student_id', 'setu_student'),
    ]
