from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('academics', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='subject',
            name='difficulty',
            field=models.PositiveSmallIntegerField(choices=[(1, '1 - Muito fácil'), (2, '2 - Fácil'), (3, '3 - Média'), (4, '4 - Difícil'), (5, '5 - Muito difícil')], default=3, help_text='Quanto esta disciplina costuma ser difícil para você.', verbose_name='dificuldade percebida'),
        ),
        migrations.AddConstraint(
            model_name='subject',
            constraint=models.CheckConstraint(condition=models.Q(('difficulty__gte', 1), ('difficulty__lte', 5)), name='academics_subject_valid_difficulty'),
        ),
    ]
