import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("academics", "0004_subject_class_times"),
        ("calendar_app", "0010_event_study_task_cascade"),
    ]

    operations = [
        migrations.AddField(
            model_name="event",
            name="class_subject",
            field=models.ForeignKey(
                blank=True, editable=False, null=True, on_delete=django.db.models.deletion.CASCADE,
                related_name="generated_classes", to="academics.subject",
            ),
        ),
    ]
