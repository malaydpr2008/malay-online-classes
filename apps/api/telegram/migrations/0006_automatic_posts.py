# Slice 023 (automatic posts): rules, what was noticed, posts made of a page (data-model.md).

import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models

SOURCES = [('course', 'New courses'), ('article', 'New articles'), ('question', 'New Answers'), ('lessons', 'New lessons')]


class Migration(migrations.Migration):

    dependencies = [
        ('telegram', '0005_events_and_members'),
    ]

    operations = [
        migrations.AddField(
            model_name='chat',
            name='language',
            field=models.CharField(choices=[('en', 'English'), ('hi', 'हिन्दी')], default='en', max_length=2),
        ),
        migrations.AddField(
            model_name='post',
            name='source',
            field=models.CharField(blank=True, choices=SOURCES, default='', max_length=8),
        ),
        migrations.AddField(
            model_name='post',
            name='source_key',
            field=models.UUIDField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='post',
            name='follows',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='postbutton',
            name='label_hi',
            field=models.CharField(blank=True, max_length=40),
        ),
        migrations.AddField(
            model_name='postbutton',
            name='url_hi',
            field=models.URLField(blank=True, max_length=500),
        ),
        migrations.CreateModel(
            name='AutoRule',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=SOURCES, max_length=8, unique=True)),
                ('mode', models.CharField(choices=[('off', 'Nothing'), ('draft', 'Make a draft, I press send'), ('send', 'Send it by itself')], default='draft', max_length=5)),
                ('targets', models.JSONField(blank=True, null=True)),
                ('since', models.DateTimeField(default=django.utils.timezone.now)),
            ],
            options={
                'ordering': ['pk'],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='Noticed',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=SOURCES, max_length=8)),
                ('key', models.UUIDField()),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('post', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='noticed', to='telegram.post')),
            ],
            options={
                'default_permissions': (),
            },
        ),
        migrations.AddConstraint(
            model_name='noticed',
            constraint=models.UniqueConstraint(fields=('kind', 'key'), name='telegram_noticed_once'),
        ),
    ]
