from apps.core.forms import OwnedModelForm
from .models import Semester, Subject


class SemesterForm(OwnedModelForm):
    class Meta:
        model = Semester
        fields = ("name", "education", "start_date", "end_date")


class SubjectForm(OwnedModelForm):
    class Meta:
        model = Subject
        fields = ("semester", "name", "teacher", "schedule", "location", "difficulty", "notes")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["difficulty"].required = False
