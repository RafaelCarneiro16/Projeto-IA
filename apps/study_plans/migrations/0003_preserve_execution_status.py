from django.db import migrations

def preserve(apps,schema_editor):
    apps.get_model('study_plans','StudyTask').objects.filter(completed=True).update(execution_state='done')

class Migration(migrations.Migration):
    dependencies=[('study_plans','0002_studyplan_education_studyplan_source_proposal_and_more')]
    operations=[migrations.RunPython(preserve,migrations.RunPython.noop)]
