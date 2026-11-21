import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='studentprofile',
            name='max_daily_study_minutes',
            field=models.PositiveSmallIntegerField(default=180, help_text='Quanto tempo, no máximo, você consegue estudar em um dia.', validators=[django.core.validators.MinValueValidator(30), django.core.validators.MaxValueValidator(720)], verbose_name='limite diário de estudo (minutos)'),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='weekly_goal_hours',
            field=models.PositiveSmallIntegerField(default=10, help_text='Quantas horas por semana você quer dedicar aos estudos.', validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(80)], verbose_name='meta semanal (horas)'),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='peak_shift',
            field=models.CharField(choices=[('no_preference', 'Sem preferência'), ('morning', 'Manhã'), ('afternoon', 'Tarde'), ('evening', 'Noite')], default='no_preference', max_length=15, verbose_name='turno em que você rende mais'),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='procrastination_level',
            field=models.PositiveSmallIntegerField(choices=[(1, '1 - Raramente'), (2, '2 - Poucas vezes'), (3, '3 - Às vezes'), (4, '4 - Frequentemente'), (5, '5 - Quase sempre')], default=3, help_text='Serve só para ajustar o plano ao seu ritmo. Não é uma avaliação sobre você.', verbose_name='com que frequência você adia o estudo?'),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='onboarding_completed',
            field=models.BooleanField(default=False, verbose_name='rotina configurada'),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='data_consent',
            field=models.BooleanField(default=False, help_text='Opcional. Permite usar seus registros, sem identificação pessoal, para treinar e avaliar o modelo do projeto. Você pode desfazer isto aqui a qualquer momento.', verbose_name='autorizo o uso dos meus dados de estudo neste projeto acadêmico'),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='data_consent_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='consentimento registrado em'),
        ),
        migrations.AddConstraint(
            model_name='studentprofile',
            constraint=models.CheckConstraint(condition=models.Q(('max_daily_study_minutes__gte', 30), ('max_daily_study_minutes__lte', 720)), name='accounts_profile_daily_minutes_range'),
        ),
        migrations.AddConstraint(
            model_name='studentprofile',
            constraint=models.CheckConstraint(condition=models.Q(('weekly_goal_hours__gte', 1), ('weekly_goal_hours__lte', 80)), name='accounts_profile_weekly_hours_range'),
        ),
        migrations.AddConstraint(
            model_name='studentprofile',
            constraint=models.CheckConstraint(condition=models.Q(('procrastination_level__gte', 1), ('procrastination_level__lte', 5)), name='accounts_profile_procrastination_range'),
        ),
        migrations.AddConstraint(
            model_name='studentprofile',
            constraint=models.CheckConstraint(condition=models.Q(('peak_shift__in', ['no_preference', 'morning', 'afternoon', 'evening'])), name='accounts_profile_valid_peak_shift'),
        ),
    ]
