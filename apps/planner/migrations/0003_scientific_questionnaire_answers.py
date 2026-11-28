from django.db import migrations, models


def preserve_previous_answers(apps, schema_editor):
    StudyStyleAnswer = apps.get_model("planner", "StudyStyleAnswer")
    for answer in StudyStyleAnswer.objects.all().iterator():
        if not answer.question_key.startswith("legacy_"):
            answer.question_key = f"legacy_{answer.question_key}"
            answer.save(update_fields=["question_key"])


class Migration(migrations.Migration):

    dependencies = [
        ("planner", "0002_studystyleanswer"),
    ]

    operations = [
        migrations.RunPython(preserve_previous_answers, migrations.RunPython.noop),
        migrations.RemoveConstraint(
            model_name="studystyleanswer",
            name="planner_style_answer_valid_value",
        ),
        migrations.AlterField(
            model_name="studystyleanswer",
            name="value",
            field=models.CharField(max_length=30, verbose_name="resposta"),
        ),
        migrations.AlterField(
            model_name="studystyleanswer",
            name="value",
            field=models.JSONField(verbose_name="resposta"),
        ),
    ]
