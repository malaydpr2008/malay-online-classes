# Slice 020 (Telegram link): the proven phone number, and consents that can be withdrawn.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0006_profile_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='consentrecord',
            name='action',
            field=models.CharField(choices=[('given', 'Given'), ('withdrawn', 'Withdrawn')], default='given', max_length=10),
        ),
        migrations.AddField(
            model_name='consentrecord',
            name='text_version',
            field=models.CharField(blank=True, max_length=16),
        ),
        migrations.AddField(
            model_name='user',
            name='phone_verified_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='user',
            name='verified_phone',
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AlterField(
            model_name='consentrecord',
            name='purpose',
            field=models.CharField(choices=[('account', 'Account (terms & privacy)'), ('telegram_updates', 'Updates on Telegram')], max_length=32),
        ),
        migrations.AlterField(
            model_name='consentrecord',
            name='source',
            field=models.CharField(choices=[('email_signup', 'Email sign-up'), ('google', 'Google'), ('facebook', 'Facebook'), ('dummy', 'Dummy (tests)'), ('telegram', 'Telegram bot'), ('website', 'Website')], max_length=16),
        ),
    ]
