# Slice 024 (Vidya Setu opens): institutes, their people, invitations and records (data-model.md).

import django.contrib.postgres.fields
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

ROLES = [('head', 'Head'), ('front_desk', 'Front desk'), ('page_manager', 'Page manager'), ('teacher', 'Teacher')]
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
]


def roles():
    return django.contrib.postgres.fields.ArrayField(base_field=models.CharField(choices=ROLES, max_length=20), size=None)


def person(on_delete, **more):
    return models.ForeignKey(on_delete=on_delete, related_name='+', to=settings.AUTH_USER_MODEL, **more)


def of_institute(kind=models.ForeignKey):
    return kind(on_delete=django.db.models.deletion.CASCADE, related_name='+', to='setu.institute')


def key():
    return models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')


SET_NULL = django.db.models.deletion.SET_NULL
CASCADE = django.db.models.deletion.CASCADE


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='SetuSettings',
            fields=[
                ('id', key()),
                ('open_to_members', models.BooleanField(default=False, help_text='Off: only our own staff can open an institute.', verbose_name='Open to every member')),
            ],
            options={
                'verbose_name': 'Vidya Setu',
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='Institute',
            fields=[
                ('id', key()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('slug', models.SlugField(max_length=60, unique=True)),
                ('kind', models.CharField(choices=[('coaching', 'Coaching institute'), ('school', 'School'), ('college', 'College')], max_length=10)),
                ('name', models.CharField(max_length=120)),
                ('city', models.CharField(max_length=80)),
                ('address', models.CharField(max_length=300)),
                ('phone', models.CharField(max_length=20, validators=[django.core.validators.RegexValidator(message='Enter the phone number in international format, e.g. +919876543210.', regex='^\\+[1-9]\\d{7,14}$')])),
                ('teaches', models.CharField(max_length=500)),
                ('status', models.CharField(choices=[('waiting', 'Waiting for you'), ('approved', 'Open'), ('declined', 'Declined'), ('paused', 'Paused')], default='waiting', max_length=10)),
                ('reason', models.CharField(blank=True, max_length=500)),
                ('applied_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('decided_at', models.DateTimeField(blank=True, null=True)),
                ('applied_by', person(SET_NULL, blank=True, null=True)),
                ('decided_by', person(SET_NULL, blank=True, null=True)),
            ],
            options={
                'ordering': ['name', 'pk'],
                'permissions': [('run_setu', 'Can approve institutes and pause them')],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='Paper',
            fields=[
                ('id', key()),
                ('content', models.BinaryField()),
                ('kind', models.CharField(choices=[('image/jpeg', 'Photo'), ('application/pdf', 'PDF')], max_length=20)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('institute', of_institute(models.OneToOneField)),
            ],
            options={'default_permissions': ()},
        ),
        migrations.CreateModel(
            name='Person',
            fields=[
                ('id', key()),
                ('roles', roles()),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('institute', of_institute()),
                ('user', person(CASCADE)),
            ],
            options={
                'ordering': ['created_at', 'pk'],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='Invite',
            fields=[
                ('id', key()),
                ('name', models.CharField(max_length=80)),
                ('roles', roles()),
                ('digest', models.CharField(max_length=64, unique=True)),
                ('expires_at', models.DateTimeField()),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('institute', of_institute()),
                ('made_by', person(SET_NULL, null=True)),
            ],
            options={
                'ordering': ['created_at', 'pk'],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='Record',
            fields=[
                ('id', key()),
                ('action', models.CharField(choices=ACTIONS, max_length=20)),
                ('detail', models.JSONField(default=dict)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('actor', person(SET_NULL, null=True)),
                ('institute', of_institute()),
                ('subject', person(SET_NULL, null=True)),
            ],
            options={
                'ordering': ['-created_at', '-pk'],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='StepCode',
            fields=[
                ('id', key()),
                ('digest', models.CharField(max_length=64)),
                ('expires_at', models.DateTimeField()),
                ('tries', models.PositiveSmallIntegerField(default=0)),
                ('user', models.OneToOneField(on_delete=CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={'default_permissions': ()},
        ),
        migrations.AddConstraint(
            model_name='institute',
            constraint=models.UniqueConstraint(condition=models.Q(('status', 'waiting')), fields=('applied_by',), name='setu_one_waiting_application'),
        ),
        migrations.AddConstraint(
            model_name='person',
            constraint=models.UniqueConstraint(fields=('institute', 'user'), name='setu_person_once'),
        ),
        migrations.AddConstraint(
            model_name='person',
            constraint=models.CheckConstraint(condition=models.Q(('roles__len__gt', 0)), name='setu_person_has_a_role'),
        ),
        migrations.AddIndex(
            model_name='record',
            index=models.Index(fields=['institute', '-created_at'], name='setu_record_idx'),
        ),
    ]
