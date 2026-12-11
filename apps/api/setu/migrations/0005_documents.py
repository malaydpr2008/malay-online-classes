# Slice 026, delivery A: documents of an institute (specs/026-vidya-setu-documents/data-model.md).
# As in 0002, PostgreSQL's own key for the student is the pair (institute_id, student_id).

import importlib

import django.contrib.postgres.fields
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

first = importlib.import_module("setu.migrations.0002_students")
slips = importlib.import_module("setu.migrations.0003_slips_and_papers")
before = importlib.import_module("setu.migrations.0004_public_page")

SET_NULL = django.db.models.deletion.SET_NULL
KINDS = [
    ('receipt', 'Receipt'),
    ('admission', 'Admission letter'),
    ('studies', '"Studies here" letter'),
    ('card', 'Identity card'),
]
ACTIONS = [
    *before.ACTIONS,
    ('document_made', 'Document made'),
    ('document_cancelled', 'Document cancelled'),
    ('documents_set', 'Document settings changed'),
    ('receipts_downloaded', 'Receipt list downloaded'),
    ('attendance_downloaded', 'Attendance downloaded'),
]
LOG = [*slips.LOG, ('document', 'Document made')]


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('setu', '0004_public_page'),
    ]

    operations = [
        migrations.AlterField(
            model_name='record',
            name='action',
            field=models.CharField(choices=ACTIONS, max_length=30),
        ),
        migrations.AlterField(
            model_name='studentlog',
            name='action',
            field=models.CharField(choices=LOG, max_length=20),
        ),
        migrations.AlterField(
            model_name='series',
            name='kind',
            field=models.CharField(choices=[('student', 'Student'), *KINDS], max_length=10),
        ),
        migrations.CreateModel(
            name='DocumentSettings',
            fields=[
                ('id', first.key()),
                ('signer_name', models.CharField(blank=True, max_length=80)),
                ('signer_title', models.CharField(blank=True, max_length=60)),
                ('receipt_note', models.CharField(blank=True, max_length=200)),
                ('kinds', django.contrib.postgres.fields.ArrayField(base_field=models.CharField(choices=KINDS, max_length=10), default=list, size=None)),
                ('changed_at', models.DateTimeField(blank=True, null=True)),
                ('changed_by', first.member(SET_NULL, blank=True, null=True)),
                ('institute', first.of_institute(models.OneToOneField)),
            ],
            options={'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='IssuedDocument',
            fields=[
                ('id', first.key()),
                ('kind', models.CharField(choices=KINDS, max_length=10)),
                ('number', models.CharField(max_length=20)),
                ('fy', models.PositiveSmallIntegerField()),
                ('code', models.CharField(max_length=10, unique=True)),
                ('language', models.CharField(max_length=2)),
                ('values', models.JSONField()),
                ('search', models.TextField()),
                ('made_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('cancelled_at', models.DateTimeField(blank=True, null=True)),
                ('reason', models.CharField(blank=True, max_length=200)),
                ('cancelled_by', first.member(SET_NULL, blank=True, null=True)),
                ('made_by', first.member(SET_NULL, null=True)),
                ('institute', first.of_institute()),
                ('student', first.within('setu.student', SET_NULL, blank=True, null=True)),
            ],
            options={'ordering': ['-made_at', '-pk'], 'abstract': False, 'default_permissions': ()},
        ),
        migrations.AddIndex(
            model_name='issueddocument',
            index=models.Index(fields=['institute', 'kind', '-made_at'], name='setu_document_idx'),
        ),
        first.unique('issueddocument', 'setu_document_number', 'institute', 'kind', 'number'),
        first.unique(
            'issueddocument',
            'setu_one_live_card',
            'institute',
            'student',
            condition=models.Q(('cancelled_at__isnull', True), ('kind', 'card')),
        ),
        first.pair_key('setu_issueddocument', 'student_id', 'setu_student'),
    ]
