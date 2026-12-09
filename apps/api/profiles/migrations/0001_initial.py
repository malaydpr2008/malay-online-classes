# Slice 019 (member profiles): questions, choices and answers (data-model.md).

import django.contrib.postgres.fields
import django.contrib.postgres.indexes
import django.core.validators
import django.db.models.deletion
import modelcluster.fields
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ProfileQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('key', models.SlugField(help_text="Never shown; can't be changed once created", max_length=64, unique=True)),
                ('kind', models.CharField(choices=[('text', 'Short text'), ('choice', 'One choice'), ('multi', 'Several choices'), ('subjects', "Subjects (several, from the site's Subjects)")], default='text', max_length=16)),
                ('label_en', models.CharField(max_length=120, verbose_name='question (English)')),
                ('label_hi', models.CharField(blank=True, help_text='Empty: English is shown', max_length=120, verbose_name='question (Hindi)')),
                ('hint_en', models.CharField(blank=True, max_length=200, verbose_name='hint (English)')),
                ('hint_hi', models.CharField(blank=True, max_length=200, verbose_name='hint (Hindi)')),
                ('max_length', models.PositiveSmallIntegerField(default=120, help_text='Short text only: the longest answer allowed (up to 300)', validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(300)])),
                ('sort_order', models.IntegerField(default=0)),
                ('archived', models.BooleanField(default=False, help_text='Hidden from members; past answers are kept')),
            ],
            options={
                'verbose_name': 'profile question',
                'ordering': ['sort_order', 'pk'],
            },
        ),
        migrations.CreateModel(
            name='ProfileChoice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sort_order', models.IntegerField(blank=True, editable=False, null=True)),
                ('key', models.SlugField(help_text="Never shown; can't be changed once created", max_length=64)),
                ('label_en', models.CharField(max_length=80, verbose_name='choice (English)')),
                ('label_hi', models.CharField(blank=True, max_length=80, verbose_name='choice (Hindi)')),
                ('archived', models.BooleanField(default=False, help_text='No longer offered; past answers still show')),
                ('question', modelcluster.fields.ParentalKey(on_delete=django.db.models.deletion.CASCADE, related_name='choices', to='profiles.profilequestion')),
            ],
            options={
                'ordering': ['sort_order'],
                'abstract': False,
                'constraints': [models.UniqueConstraint(fields=('question', 'key'), name='profiles_choice_key_per_question')],
            },
        ),
        migrations.AddField(
            model_name='profilequestion',
            name='shown_if',
            field=models.ForeignKey(blank=True, help_text='Show this question only when the member picked this choice', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='profiles.profilechoice'),
        ),
        migrations.CreateModel(
            name='ProfileAnswer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.CharField(blank=True, max_length=300)),
                ('choices', django.contrib.postgres.fields.ArrayField(base_field=models.CharField(max_length=64), blank=True, default=list, size=None)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('question', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='answers', to='profiles.profilequestion')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='profile_answers', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [django.contrib.postgres.indexes.GinIndex(fields=['choices'], name='profiles_answer_choices_gin'), models.Index(fields=['question', 'user'], name='profiles_answer_question_user')],
                'constraints': [models.UniqueConstraint(fields=('user', 'question'), name='profiles_answer_one_per_question')],
            },
        ),
    ]
