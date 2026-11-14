from apps.core.forms import OwnedModelForm
from .models import Semester, Subject


class SemesterForm(OwnedModelForm):
    class Meta:
        model = Semester
        fields = ("name", "start_date", "end_date")


class SubjectForm(OwnedModelForm):
    class Meta:
        model = Subject
        fields = ("semester", "name", "teacher", "schedule", "location", "notes")
