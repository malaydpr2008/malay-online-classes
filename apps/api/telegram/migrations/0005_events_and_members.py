# Slice 022 (Telegram workspace II): events, messages to members, saved texts (data-model.md).

import django.db.models.deletion
import django.utils.timezone
import wagtail.fields
from django.conf import settings
from django.db import migrations, models

KINDS = [('start', 'Start'), ('stop', 'Stop'), ('contact', 'Contact'), ('disconnect', 'Disconnect'), ('help', 'Help'), ('blocked', 'Blocked'), ('unblocked', 'Unblocked'), ('ignored', 'Ignored'), ('chat', 'Chat'), ('join_request', 'Join Request'), ('member', 'Member'), ('topic', 'Topic'), ('groups', 'Groups'), ('answer', 'Answer')]
OUTCOMES = [('ok', 'Ok'), ('expired', 'Expired'), ('mismatch', 'Mismatch'), ('not_own_contact', 'Not Own Contact'), ('taken', 'Taken'), ('stranger', 'Stranger'), ('error', 'Error'), ('approved', 'Approved'), ('declined', 'Declined'), ('waiting', 'Waiting'), ('left_chat', 'Left Chat'), ('too_late', 'Too Late'), ('unknown_event', 'Unknown Event')]


class Migration(migrations.Migration):

    dependencies = [
        ('telegram', '0004_run_telegram_permission'),
        ('wagtailimages', '0027_image_description'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name='handledupdate',
            name='kind',
            field=models.CharField(choices=KINDS, default='ignored', max_length=16),
        ),
        migrations.AlterField(
            model_name='handledupdate',
            name='outcome',
            field=models.CharField(choices=OUTCOMES, default='ok', max_length=16),
        ),
        migrations.CreateModel(
            name='Event',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=120, verbose_name='Name')),
                ('starts_at', models.DateTimeField(help_text='India time.', verbose_name='Starts')),
                ('ends_at', models.DateTimeField(blank=True, help_text='If you like.', null=True, verbose_name='Ends')),
                ('place', models.CharField(blank=True, help_text='Where, for example “Our centre, room 2”.', max_length=200)),
                ('link', models.URLField(blank=True, help_text='For an online event: the meeting or page. It becomes a button.', max_length=500, verbose_name='Web link')),
                ('body', wagtail.fields.RichTextField(blank=True, verbose_name='A few words')),
                ('language', models.CharField(choices=[('en', 'English'), ('hi', 'हिन्दी')], default='en', help_text='For the day, the time and the buttons. Write the name and text in it too.', max_length=2)),
                ('targets', models.JSONField(blank=True, default=list)),
                ('remind_1d', models.BooleanField(default=True, verbose_name='Remind a day before')),
                ('remind_1h', models.BooleanField(default=True, verbose_name='Remind an hour before')),
                ('tell_people', models.BooleanField(default=True, help_text='Members who tapped Going or Maybe get the last reminder from the bot.', verbose_name='Remind people themselves too')),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('scheduled', 'Scheduled'), ('announced', 'Announced'), ('cancelled', 'Cancelled'), ('deleted', 'Deleted everywhere')], default='draft', max_length=9)),
                ('announce_at', models.DateTimeField(blank=True, null=True)),
                ('announced_at', models.DateTimeField(blank=True, null=True)),
                ('cancelled_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('going', models.PositiveIntegerField(default=0)),
                ('maybe', models.PositiveIntegerField(default=0)),
                ('not_going', models.PositiveIntegerField(default=0)),
                ('author', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('image', models.ForeignKey(blank=True, help_text="If you like. It can't be changed after the announcement.", null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='wagtailimages.image', verbose_name='Picture')),
            ],
            options={
                'verbose_name': 'Telegram event',
                'ordering': ['-starts_at'],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='EventAnswer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('person', models.CharField(max_length=64)),
                ('answer', models.CharField(choices=[('going', 'Going'), ('maybe', 'Maybe'), ('not_going', "Can't")], max_length=9)),
                ('changed_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('event', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='answers', to='telegram.event')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='telegram_event_answers', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['pk'],
                'default_permissions': (),
                'indexes': [models.Index(fields=['person'], name='telegram_answer_person')],
                'constraints': [models.UniqueConstraint(fields=('event', 'person'), name='telegram_one_answer')],
            },
        ),
        migrations.CreateModel(
            name='SavedText',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=80, unique=True)),
                ('body', wagtail.fields.RichTextField(verbose_name='Text')),
                ('body_hi', wagtail.fields.RichTextField(blank=True, verbose_name='Text in Hindi')),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('changed_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'saved text',
                'ordering': ['name'],
                'default_permissions': (),
            },
        ),
        migrations.AddField(
            model_name='delivery',
            name='shown',
            field=models.JSONField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='post',
            name='to',
            field=models.CharField(choices=[('chats', 'Groups and channels'), ('members', 'Members themselves')], default='chats', max_length=8),
        ),
        migrations.AddField(
            model_name='post',
            name='audience',
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name='post',
            name='event',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='posts', to='telegram.event'),
        ),
        migrations.AddField(
            model_name='post',
            name='part',
            field=models.CharField(blank=True, choices=[('', 'Not of an event'), ('announcement', 'Announcement'), ('reminder_1d', 'Reminder, a day before'), ('reminder_1h', 'Reminder, an hour before'), ('reminder_old', 'Reminder, before the time changed'), ('changed', 'Notice of a change'), ('cancelled', 'Notice that it is cancelled')], default='', max_length=12),
        ),
        migrations.AddField(
            model_name='post',
            name='counts',
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name='post',
            name='body_hi',
            field=wagtail.fields.RichTextField(blank=True, help_text='If you like. Members who chose Hindi on the website get this one.', verbose_name='Text in Hindi'),
        ),
        migrations.AlterField(
            model_name='post',
            name='status',
            field=models.CharField(choices=[('draft', 'Draft'), ('scheduled', 'Scheduled'), ('sending', 'Sending'), ('sent', 'Sent'), ('partly_failed', 'Sent, some failed'), ('failed', 'Failed'), ('deleted', 'Deleted everywhere'), ('stopped', 'Stopped by staff')], default='draft', max_length=13),
        ),
        migrations.AddConstraint(
            model_name='post',
            constraint=models.UniqueConstraint(condition=models.Q(('part__in', ['announcement', 'reminder_1d', 'reminder_1h', 'cancelled'])), fields=('event', 'part', 'to'), name='telegram_event_part_once'),
        ),
        migrations.CreateModel(
            name='MemberDelivery',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('waiting', 'Waiting'), ('sending', 'Sending'), ('sent', 'Got it'), ('blocked', 'Blocked the bot'), ('off', 'Turned messages off'), ('failed', 'Failed'), ('unknown', 'Not sure'), ('stopped', 'Not sent: you stopped it'), ('deleted', 'Deleted')], default='waiting', max_length=8)),
                ('message_ids', models.JSONField(blank=True, default=list)),
                ('error', models.CharField(blank=True, max_length=255)),
                ('note', models.CharField(blank=True, max_length=255)),
                ('tries', models.PositiveSmallIntegerField(default=0)),
                ('not_before', models.DateTimeField(blank=True, null=True)),
                ('claimed_at', models.DateTimeField(blank=True, null=True)),
                ('sent_at', models.DateTimeField(blank=True, null=True)),
                ('post', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='member_deliveries', to='telegram.post')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='telegram_messages', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['pk'],
                'default_permissions': (),
                'indexes': [models.Index(fields=['post', 'status'], name='telegram_member_post_status')],
                'constraints': [models.UniqueConstraint(fields=('post', 'user'), name='telegram_member_delivery_once')],
            },
        ),
    ]
