# Slice 020 (Telegram link): connections, connect codes, handled updates, the switch (data-model.md).

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='HandledUpdate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('update_id', models.BigIntegerField(unique=True)),
                ('kind', models.CharField(choices=[('start', 'Start'), ('stop', 'Stop'), ('contact', 'Contact'), ('disconnect', 'Disconnect'), ('help', 'Help'), ('blocked', 'Blocked'), ('unblocked', 'Unblocked'), ('ignored', 'Ignored')], default='ignored', max_length=16)),
                ('outcome', models.CharField(choices=[('ok', 'Ok'), ('expired', 'Expired'), ('mismatch', 'Mismatch'), ('not_own_contact', 'Not Own Contact'), ('taken', 'Taken'), ('stranger', 'Stranger'), ('error', 'Error')], default='ok', max_length=16)),
                ('created_at', models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
            ],
            options={
                'verbose_name': 'handled update',
            },
        ),
        migrations.CreateModel(
            name='TelegramSettings',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('open_to_members', models.BooleanField(default=False, help_text='Off: only staff see “Connect Telegram” on the website.', verbose_name='Open to all members')),
            ],
            options={
                'verbose_name': 'Telegram',
                'permissions': [('manage_telegram', 'Can manage the Telegram bot')],
                'default_permissions': (),
            },
        ),
        migrations.CreateModel(
            name='LinkCode',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code_hash', models.CharField(max_length=64, unique=True)),
                ('consent_text_version', models.CharField(max_length=16)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('expires_at', models.DateTimeField()),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='telegram_code', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'connect code',
            },
        ),
        migrations.CreateModel(
            name='TelegramAccount',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tg_user_id', models.BigIntegerField(unique=True)),
                ('first_name', models.CharField(blank=True, max_length=128)),
                ('username', models.CharField(blank=True, max_length=64)),
                ('linked_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('updates_off_at', models.DateTimeField(blank=True, null=True)),
                ('blocked_at', models.DateTimeField(blank=True, null=True)),
                ('phone_mismatch_at', models.DateTimeField(blank=True, null=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='telegram', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Telegram connection',
            },
        ),
    ]
