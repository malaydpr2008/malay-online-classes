# Slice 025: courses, batches, registrations and students (specs/025-vidya-setu-students/data-model.md).
#
# References inside one institute are made without Django's own key: PostgreSQL gets the pair
# (institute_id, x_id) instead, at the end of this file (research R1).

import django.contrib.postgres.fields
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

CASCADE = django.db.models.deletion.CASCADE
RESTRICT = django.db.models.deletion.RESTRICT
SET_NULL = django.db.models.deletion.SET_NULL
NOW = django.utils.timezone.now

ACTIONS = [
    ('applied', 'Applied'),
    ('corrected', 'Corrected the application'),
    ('approved', 'Approved'),
    ('declined', 'Declined'),
    ('paused', 'Paused'),
    ('resumed', 'Opened again'),
    ('renamed', 'Name changed'),
    ('head_link', 'Link for a new head made'),
    ('invited', 'Invitation made'),
    ('invite_withdrawn', 'Invitation taken back'),
    ('joined', 'Joined'),
    ('roles_changed', 'Roles changed'),
    ('removed', 'Removed'),
    ('left', 'Left'),
    ('details_changed', 'Details changed'),
    ('course_saved', 'Course changed'),
    ('course_deleted', 'Course deleted'),
    ('batch_saved', 'Batch changed'),
    ('batch_deleted', 'Batch deleted'),
    ('form_changed', 'Registration form changed'),
    ('student_deleted', 'Student deleted'),
]
LOG = [
    ('added', 'Added'),
    ('opened', 'Looked at'),
    ('changed', 'Changed'),
    ('batch', 'Batch changed'),
    ('left', 'Left the institute'),
    ('back', 'Came back'),
    ('connected', 'Account connected'),
    ('disconnected', 'Account removed'),
]
# child table, column, parent table
PAIRS = [
    ('setu_batch', 'course_id', 'setu_course'),
    ('setu_batch', 'teacher_id', 'setu_person'),
    ('setu_student', 'course_id', 'setu_course'),
    ('setu_student', 'batch_id', 'setu_batch'),
    ('setu_registration', 'course_id', 'setu_course'),
    ('setu_registration', 'student_id', 'setu_student'),
    ('setu_studentaccess', 'student_id', 'setu_student'),
    ('setu_studentlog', 'student_id', 'setu_student'),
]


def key():
    return models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')


def of_institute(kind=models.ForeignKey):
    return kind(on_delete=CASCADE, related_name='+', to='setu.institute')


def member(on_delete, **more):
    return models.ForeignKey(on_delete=on_delete, related_name='+', to=settings.AUTH_USER_MODEL, **more)


def within(to, on_delete, **more):
    return models.ForeignKey(db_constraint=False, on_delete=on_delete, related_name='+', to=to, **more)


def agreement():
    return [
        ('agreed_version', models.CharField(blank=True, max_length=20)),
        ('agreed_name', models.CharField(blank=True, max_length=120)),
        ('agreed_at', models.DateTimeField(blank=True, null=True)),
    ]


def unique(model, name, *fields, **more):
    return migrations.AddConstraint(
        model_name=model, constraint=models.UniqueConstraint(fields=fields, name=name, **more)
    )


def pair_key(table, column, parent):
    name = f'{table}_{column}_pair_fk'
    return migrations.RunSQL(
        f'ALTER TABLE {table} ADD CONSTRAINT {name} FOREIGN KEY (institute_id, {column}) '
        f'REFERENCES {parent} (institute_id, id) DEFERRABLE INITIALLY DEFERRED',
        f'ALTER TABLE {table} DROP CONSTRAINT {name}',
    )


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('setu', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='record',
            name='action',
            field=models.CharField(choices=ACTIONS, max_length=20),
        ),
        migrations.CreateModel(
            name='Course',
            fields=[
                ('id', key()),
                ('name', models.CharField(max_length=120)),
                ('about', models.CharField(blank=True, max_length=500)),
                ('subjects', django.contrib.postgres.fields.ArrayField(base_field=models.CharField(max_length=60), blank=True, default=list, size=None)),
                ('in_form', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(default=NOW)),
                ('institute', of_institute()),
            ],
            options={'ordering': ['name', 'pk'], 'abstract': False, 'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='Batch',
            fields=[
                ('id', key()),
                ('name', models.CharField(max_length=60)),
                ('days', django.contrib.postgres.fields.ArrayField(base_field=models.PositiveSmallIntegerField(), size=None)),
                ('starts', models.TimeField()),
                ('ends', models.TimeField()),
                ('room', models.CharField(blank=True, max_length=60)),
                ('seats', models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(500)])),
                ('closed', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(default=NOW)),
                ('institute', of_institute()),
                ('course', within('setu.course', RESTRICT)),
                ('teacher', within('setu.person', SET_NULL, blank=True, null=True)),
            ],
            options={
                'ordering': ['closed', 'course__name', 'starts', 'name', 'pk'],
                'abstract': False,
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='FormChoices',
            fields=[
                ('id', key()),
                ('hidden', django.contrib.postgres.fields.ArrayField(base_field=models.CharField(max_length=40), blank=True, default=list, size=None)),
                ('questions', models.JSONField(blank=True, default=list)),
                ('institute', of_institute(models.OneToOneField)),
            ],
            options={'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='Student',
            fields=[
                ('id', key()),
                *agreement(),
                ('number', models.CharField(max_length=12)),
                ('name', models.CharField(max_length=120)),
                ('born', models.DateField()),
                ('phone', models.CharField(max_length=20)),
                ('details', models.JSONField(default=dict)),
                ('language', models.CharField(default='hi', max_length=2)),
                ('status', models.CharField(choices=[('active', 'Active'), ('left', 'Left')], default='active', max_length=10)),
                ('search', models.TextField()),
                ('created_at', models.DateTimeField(default=NOW)),
                ('institute', of_institute()),
                ('course', within('setu.course', RESTRICT)),
                ('batch', within('setu.batch', RESTRICT, blank=True, null=True)),
            ],
            options={'ordering': ['name', 'pk'], 'abstract': False, 'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='Registration',
            fields=[
                ('id', key()),
                *agreement(),
                ('for_self', models.BooleanField()),
                ('name', models.CharField(blank=True, max_length=120)),
                ('born', models.DateField(null=True)),
                ('phone', models.CharField(blank=True, max_length=20)),
                ('details', models.JSONField(default=dict)),
                ('language', models.CharField(default='hi', max_length=2)),
                ('status', models.CharField(choices=[('new', 'New'), ('contact', 'In contact'), ('waiting', 'Waiting list'), ('accepted', 'Accepted'), ('declined', 'Declined')], default='new', max_length=10)),
                ('reason', models.CharField(blank=True, max_length=500)),
                ('opened_at', models.DateTimeField(blank=True, null=True)),
                ('decided_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=NOW)),
                ('institute', of_institute()),
                ('sent_by', member(SET_NULL, null=True)),
                ('decided_by', member(SET_NULL, blank=True, null=True)),
                ('course', within('setu.course', RESTRICT)),
                ('student', within('setu.student', CASCADE, blank=True, null=True)),
            ],
            options={'ordering': ['-created_at', '-pk'], 'abstract': False, 'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='StudentAccess',
            fields=[
                ('id', key()),
                ('relation', models.CharField(choices=[('self', 'The student'), ('parent', 'A parent')], max_length=10)),
                ('created_at', models.DateTimeField(default=NOW)),
                ('institute', of_institute()),
                ('student', within('setu.student', CASCADE)),
                ('user', member(CASCADE)),
            ],
            options={'ordering': ['created_at', 'pk'], 'abstract': False, 'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='StudentLog',
            fields=[
                ('id', key()),
                ('action', models.CharField(choices=LOG, max_length=20)),
                ('detail', models.JSONField(default=dict)),
                ('created_at', models.DateTimeField(default=NOW)),
                ('institute', of_institute()),
                ('student', within('setu.student', CASCADE)),
                ('by', member(SET_NULL, null=True)),
            ],
            options={'ordering': ['-created_at', '-pk'], 'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='Series',
            fields=[
                ('id', key()),
                ('kind', models.CharField(choices=[('student', 'Student')], max_length=10)),
                ('year', models.PositiveSmallIntegerField()),
                ('last', models.PositiveIntegerField(default=0)),
                ('institute', of_institute()),
            ],
            options={'abstract': False, 'default_permissions': ()},
        ),
        unique('person', 'setu_person_pair', 'institute', 'id'),
        unique('course', 'setu_course_pair', 'institute', 'id'),
        unique('course', 'setu_course_name_once', 'institute', 'name'),
        unique('batch', 'setu_batch_pair', 'institute', 'id'),
        unique('batch', 'setu_batch_name_once', 'course', 'name'),
        migrations.AddConstraint(
            model_name='batch',
            constraint=models.CheckConstraint(condition=models.Q(('ends__gt', models.F('starts'))), name='setu_batch_times'),
        ),
        unique('student', 'setu_student_pair', 'institute', 'id'),
        unique('student', 'setu_student_number', 'institute', 'number'),
        migrations.AddIndex(
            model_name='student',
            index=models.Index(fields=['institute', 'status', 'name'], name='setu_student_idx'),
        ),
        migrations.AddConstraint(
            model_name='registration',
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(('status', 'accepted'), ('student__isnull', False)),
                    models.Q(models.Q(('status', 'accepted'), _negated=True), ('student__isnull', True)),
                    _connector='OR',
                ),
                name='setu_accepted_is_a_student',
            ),
        ),
        migrations.AddIndex(
            model_name='registration',
            index=models.Index(fields=['institute', 'status'], name='setu_registration_idx'),
        ),
        unique('studentaccess', 'setu_access_once', 'student', 'user'),
        unique('studentaccess', 'setu_access_one_self', 'student', condition=models.Q(('relation', 'self'))),
        migrations.AddIndex(
            model_name='studentlog',
            index=models.Index(fields=['student', '-created_at'], name='setu_log_idx'),
        ),
        unique('series', 'setu_series_once', 'institute', 'kind', 'year'),
        *(pair_key(*row) for row in PAIRS),
    ]
