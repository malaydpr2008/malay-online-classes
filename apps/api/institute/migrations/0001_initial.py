# Written by hand on a machine without the API toolchain (slice 016). The `body` StreamField
# carries a placeholder block definition: `just makemigrations` regenerates the real one as a
# follow-up `alter_institutepage_body` migration (StreamField definitions don't change the
# column, which is jsonb either way).

import uuid

import django.contrib.postgres.fields
import django.core.validators
import django.db.models.deletion
import wagtail.fields
import wagtail_headless_preview.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('wagtailcore', '0098_apitoken'),
        ('wagtailimages', '0027_image_description'),
    ]

    operations = [
        migrations.CreateModel(
            name='InstitutePage',
            fields=[
                ('page_ptr', models.OneToOneField(auto_created=True, on_delete=django.db.models.deletion.CASCADE, parent_link=True, primary_key=True, serialize=False, to=settings.WAGTAIL_PAGE_MODEL)),
                ('body', wagtail.fields.StreamField([], blank=True)),
                ('noindex', models.BooleanField(default=False, verbose_name='Hide from search engines')),
                ('social_image', models.ForeignKey(blank=True, help_text='Shown when the page is shared (cropped to 1200 by 630)', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='wagtailimages.image')),
            ],
            options={
                'verbose_name': 'Institute page',
            },
            bases=(wagtail_headless_preview.models.HeadlessPreviewMixin, 'wagtailcore.page'),
        ),
        migrations.CreateModel(
            name='PartnerInstitute',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('translation_key', models.UUIDField(default=uuid.uuid4, editable=False)),
                ('name', models.CharField(max_length=80)),
                ('address', models.TextField(blank=True, max_length=300)),
                ('whatsapp_message', models.CharField(default='Hello Shreeji Tutorials, I would like to know about your classes.', help_text="Typed into the visitor's WhatsApp when they tap “WhatsApp us”", max_length=200)),
                ('whatsapp', models.CharField(blank=True, help_text='Digits only, with country code (e.g. 919876543210).', max_length=15, validators=[django.core.validators.RegexValidator('^\\d{8,15}$', 'Digits only, with country code (e.g. 919876543210).')])),
                ('phone', models.CharField(blank=True, max_length=20)),
                ('opens_at', models.TimeField(blank=True, help_text='Indian time', null=True)),
                ('closes_at', models.TimeField(blank=True, help_text='Indian time', null=True)),
                ('open_days', django.contrib.postgres.fields.ArrayField(base_field=models.PositiveSmallIntegerField(choices=[(1, 'Monday'), (2, 'Tuesday'), (3, 'Wednesday'), (4, 'Thursday'), (5, 'Friday'), (6, 'Saturday'), (7, 'Sunday')]), blank=True, default=list, help_text='Leave empty to show the opening times without days', size=None)),
                ('locale', models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='wagtailcore.locale', verbose_name='locale')),
            ],
            options={
                'verbose_name': 'Partner institute',
                'verbose_name_plural': 'Partner institute',
                'abstract': False,
                'constraints': [models.UniqueConstraint(fields=('locale',), name='institute_partner_locale')],
                'unique_together': {('translation_key', 'locale')},
            },
        ),
    ]
