import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('calendar_app', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='event',
            name='weight',
            field=models.PositiveSmallIntegerField(blank=True, help_text='Opcional. Ajuda o planejador a priorizar provas mais importantes.', null=True, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(100)], verbose_name='peso na nota (%)'),
        ),
        migrations.AddField(
            model_name='event',
            name='status',
            field=models.CharField(choices=[('planned', 'Planejado'), ('done', 'Cumprido'), ('missed', 'Não cumprido')], default='planned', help_text='Para sessões de estudo: marque se foi cumprida.', max_length=10, verbose_name='situação'),
        ),
        migrations.AddField(
            model_name='event',
            name='source',
            field=models.CharField(choices=[('manual', 'Manual'), ('planner', 'Gerado pelo planejador')], default='manual', editable=False, max_length=10, verbose_name='origem'),
        ),
        migrations.AddConstraint(
            model_name='event',
            constraint=models.CheckConstraint(condition=models.Q(weight__isnull=True) | models.Q(weight__gte=1, weight__lte=100), name='calendar_event_valid_weight'),
        ),
        migrations.AddConstraint(
            model_name='event',
            constraint=models.CheckConstraint(condition=models.Q(weight__isnull=True) | models.Q(category__in=['exam', 'assignment']), name='calendar_event_weight_only_assessments'),
        ),
        migrations.AddConstraint(
            model_name='event',
            constraint=models.CheckConstraint(condition=models.Q(status__in=['planned', 'done', 'missed']), name='calendar_event_valid_status'),
        ),
        migrations.AddConstraint(
            model_name='event',
            constraint=models.CheckConstraint(condition=models.Q(status='planned') | models.Q(category='study'), name='calendar_event_status_only_study'),
        ),
        migrations.AddConstraint(
            model_name='event',
            constraint=models.CheckConstraint(condition=models.Q(source__in=['manual', 'planner']), name='calendar_event_valid_source'),
        ),
    ]
