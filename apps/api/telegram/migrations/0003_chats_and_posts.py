# Slice 021 (Telegram workspace I): chats, people in them, posts and their deliveries (data-model.md).

import django.db.models.deletion
import django.utils.timezone
import modelcluster.fields
import wagtail.fields
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('telegram', '0002_admin_permission'),
        ('wagtaildocs', '0014_alter_document_file_size'),
        ('wagtailimages', '0027_image_description'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name='handledupdate',
            name='kind',
            field=models.CharField(choices=[('start', 'Start'), ('stop', 'Stop'), ('contact', 'Contact'), ('disconnect', 'Disconnect'), ('help', 'Help'), ('blocked', 'Blocked'), ('unblocked', 'Unblocked'), ('ignored', 'Ignored'), ('chat', 'Chat'), ('join_request', 'Join Request'), ('member', 'Member'), ('topic', 'Topic'), ('groups', 'Groups')], default='ignored', max_length=16),
        ),
        migrations.AlterField(
            model_name='handledupdate',
            name='outcome',
            field=models.CharField(choices=[('ok', 'Ok'), ('expired', 'Expired'), ('mismatch', 'Mismatch'), ('not_own_contact', 'Not Own Contact'), ('taken', 'Taken'), ('stranger', 'Stranger'), ('error', 'Error'), ('approved', 'Approved'), ('declined', 'Declined'), ('waiting', 'Waiting'), ('left_chat', 'Left Chat')], default='ok', max_length=16),
        ),
        migrations.CreateModel(
            name='Chat',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tg_chat_id', models.BigIntegerField(unique=True)),
                ('kind', models.CharField(choices=[('group', 'Group'), ('supergroup', 'Group'), ('channel', 'Channel')], max_length=12)),
                ('title', models.CharField(max_length=255)),
                ('username', models.CharField(blank=True, max_length=64)),
                ('is_forum', models.BooleanField(default=False)),
                ('rights', models.JSONField(blank=True, default=list)),
                ('member_count', models.PositiveIntegerField(blank=True, null=True)),
                ('audience', models.JSONField(blank=True, default=dict)),
                ('join_mode', models.CharField(choices=[('off', 'No link'), ('approval', 'The bot approves'), ('open', 'Anyone with the link')], default='off', max_length=8)),
                ('invite_link', models.CharField(blank=True, max_length=255)),
                ('removed_at', models.DateTimeField(blank=True, null=True)),
                ('checked_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('added_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Telegram chat',
                'ordering': ['title', 'pk'],
                'permissions': [('run_telegram', 'Can run Telegram chats and posts')],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='Topic',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('thread_id', models.BigIntegerField()),
                ('name', models.CharField(max_length=128)),
                ('closed', models.BooleanField(default=False)),
                ('chat', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='topics', to='telegram.chat')),
            ],
            options={
                'ordering': ['name', 'pk'],
                'default_permissions': (),
                'constraints': [models.UniqueConstraint(fields=('chat', 'thread_id'), name='telegram_topic_unique')],
            },
        ),
        migrations.CreateModel(
            name='Membership',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('state', models.CharField(choices=[('in', 'In the chat'), ('left', 'Left'), ('removed', 'Removed by staff')], default='in', max_length=8)),
                ('muted_until', models.DateTimeField(blank=True, null=True)),
                ('joined_at', models.DateTimeField(blank=True, null=True)),
                ('changed_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('chat', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='memberships', to='telegram.chat')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='telegram_memberships', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-changed_at'],
                'default_permissions': (),
                'constraints': [models.UniqueConstraint(fields=('chat', 'user'), name='telegram_membership_unique')],
            },
        ),
        migrations.CreateModel(
            name='JoinRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('state', models.CharField(choices=[('waiting', 'Waiting'), ('approved', 'Approved'), ('declined', 'Declined'), ('gone', 'Taken back')], default='waiting', max_length=8)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('decided_at', models.DateTimeField(blank=True, null=True)),
                ('chat', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='join_requests', to='telegram.chat')),
                ('decided_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='telegram_join_requests', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['created_at'],
                'default_permissions': (),
                'constraints': [models.UniqueConstraint(condition=models.Q(('state', 'waiting')), fields=('chat', 'user'), name='telegram_one_waiting_request')],
            },
        ),
        migrations.CreateModel(
            name='Post',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=[('text', 'Text'), ('photos', 'Photos'), ('document', 'Document'), ('poll', 'Poll'), ('quiz', 'Quiz')], default='text', max_length=8, verbose_name='Type')),
                ('body', wagtail.fields.RichTextField(blank=True, help_text='Up to 4,096 characters; up to 1,024 with photos or a document.', verbose_name='Text')),
                ('question', models.CharField(blank=True, max_length=300)),
                ('options', models.TextField(blank=True, help_text='One answer a line, 2 to 12, up to 100 characters each.', verbose_name='Answers')),
                ('multiple', models.BooleanField(default=False, verbose_name='Allow several answers')),
                ('correct', models.PositiveSmallIntegerField(blank=True, help_text='Its line number: 1 for the first.', null=True, verbose_name='Right answer')),
                ('explanation', models.CharField(blank=True, help_text='Shown after someone answers the quiz.', max_length=200)),
                ('silent', models.BooleanField(default=False, verbose_name='Send without a sound')),
                ('pin', models.BooleanField(default=False, verbose_name='Pin it in each chat')),
                ('targets', models.JSONField(blank=True, default=list)),
                ('send_at', models.DateTimeField(blank=True, null=True)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('scheduled', 'Scheduled'), ('sending', 'Sending'), ('sent', 'Sent'), ('partly_failed', 'Sent, some failed'), ('failed', 'Failed'), ('deleted', 'Deleted everywhere')], default='draft', max_length=13)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('sent_at', models.DateTimeField(blank=True, null=True)),
                ('failures_seen_at', models.DateTimeField(blank=True, null=True)),
                ('sent_files', models.JSONField(blank=True, default=list)),
                ('author', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('document', models.ForeignKey(blank=True, help_text='Up to 25 MB, from the library.', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='wagtaildocs.document')),
            ],
            options={
                'verbose_name': 'Telegram post',
                'ordering': ['-created_at'],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='PostPhoto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sort_order', models.IntegerField(blank=True, editable=False, null=True)),
                ('image', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='wagtailimages.image')),
                ('post', modelcluster.fields.ParentalKey(on_delete=django.db.models.deletion.CASCADE, related_name='photos', to='telegram.post')),
            ],
            options={
                'ordering': ['sort_order'],
                'abstract': False,
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='PostButton',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sort_order', models.IntegerField(blank=True, editable=False, null=True)),
                ('label', models.CharField(max_length=40)),
                ('url', models.URLField(max_length=500, verbose_name='Link')),
                ('post', modelcluster.fields.ParentalKey(on_delete=django.db.models.deletion.CASCADE, related_name='buttons', to='telegram.post')),
            ],
            options={
                'ordering': ['sort_order'],
                'abstract': False,
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='Delivery',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('waiting', 'Waiting'), ('sending', 'Sending'), ('sent', 'Sent'), ('failed', 'Failed'), ('unknown', 'Not sure'), ('deleted', 'Deleted')], default='waiting', max_length=8)),
                ('message_ids', models.JSONField(blank=True, default=list)),
                ('error', models.CharField(blank=True, max_length=255)),
                ('note', models.CharField(blank=True, max_length=255)),
                ('pinned', models.BooleanField(default=False)),
                ('tries', models.PositiveSmallIntegerField(default=0)),
                ('not_before', models.DateTimeField(blank=True, null=True)),
                ('claimed_at', models.DateTimeField(blank=True, null=True)),
                ('sent_at', models.DateTimeField(blank=True, null=True)),
                ('chat', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='deliveries', to='telegram.chat')),
                ('post', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='deliveries', to='telegram.post')),
                ('topic', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='+', to='telegram.topic')),
            ],
            options={
                'ordering': ['chat__title', 'pk'],
                'default_permissions': (),
                'constraints': [models.UniqueConstraint(fields=('post', 'chat', 'topic'), name='telegram_delivery_once', nulls_distinct=False)],
            },
        ),
    ]
