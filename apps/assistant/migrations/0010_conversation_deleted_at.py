from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('assistant', '0009_agentpolicy_selected_model')]

    operations = [
        migrations.AddField(
            model_name='conversation', name='deleted_at',
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
    ]
