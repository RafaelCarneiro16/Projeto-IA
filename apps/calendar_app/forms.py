from apps.core.forms import OwnedModelForm
from .models import Event


class EventForm(OwnedModelForm):
    class Meta:
        model = Event
        fields = ("title", "category", "subject", "start", "end", "all_day", "status", "description")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "status" in self.fields:
            self.fields["status"].required = False


class AssessmentForm(EventForm):
    class Meta(EventForm.Meta):
        fields = ("title", "category", "subject", "start", "end", "all_day", "weight", "description")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [choice for choice in Event.Category.choices if choice[0] in ("exam", "assignment")]
        self.fields["category"].initial = "exam"
        self.fields["subject"].required = True
