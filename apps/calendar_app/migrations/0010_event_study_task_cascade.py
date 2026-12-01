import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('calendar_app', '0009_demand_sources_and_review_integrity'),
    ]

    operations = [
        migrations.AlterField(
            model_name='event',
            name='study_task',
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='scheduled_event',
                to='study_plans.studytask',
                verbose_name='atividade do plano',
            ),
        ),
    ]
