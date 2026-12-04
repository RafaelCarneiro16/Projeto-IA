from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("academics", "0003_educationenrollment_semester_education_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="subject",
            name="class_times",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
