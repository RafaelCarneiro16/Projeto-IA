from apps.core.forms import OwnedModelForm
from .models import StudyPlan, StudyTask


class StudyPlanForm(OwnedModelForm):
    class Meta:
        model = StudyPlan
        fields = ("name", "objective", "goal_type", "education", "start_date", "deadline", "status")


class StudyTaskForm(OwnedModelForm):
    class Meta:
        model = StudyTask
        fields = ("plan", "title", "due_date", "completed")
