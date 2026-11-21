import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='StudyStyleAnswer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('question_key', models.CharField(max_length=30, verbose_name='pergunta')),
                ('value', models.PositiveSmallIntegerField(choices=[(1, 'Discordo totalmente'), (2, 'Discordo'), (3, 'Neutro'), (4, 'Concordo'), (5, 'Concordo totalmente')], verbose_name='resposta')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'resposta do questionário de estilo',
                'verbose_name_plural': 'respostas do questionário de estilo',
                'ordering': ('question_key',),
                'constraints': [models.UniqueConstraint(fields=('user', 'question_key'), name='planner_style_answer_unique'), models.CheckConstraint(condition=models.Q(('value__gte', 1), ('value__lte', 5)), name='planner_style_answer_valid_value')],
            },
        ),
    ]
