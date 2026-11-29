from apps.core.forms import OwnedModelForm
from .models import Event


class EventForm(OwnedModelForm):
    def save(self, commit=True):
        event = super().save(commit=False)
        if event.routine_series_id:
            event.routine_override = True
        if commit:
            event.save()
            self.save_m2m()
        return event

    class Meta:
        model = Event
        fields = ("title", "category", "subject", "start", "end", "all_day", "status", "description")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "status" in self.fields:
            self.fields["status"].required = False
            category = self.data.get(self.add_prefix("category"), self.instance.category)
            if category == Event.Category.BREAK:
                self.fields["status"].choices = [(Event.Status.PLANNED, Event.Status.PLANNED.label)]
                self.fields["status"].initial = Event.Status.PLANNED


class AssessmentForm(EventForm):
    class Meta(EventForm.Meta):
        fields = ("title", "category", "subject", "start", "end", "all_day", "weight", "description")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [choice for choice in Event.Category.choices if choice[0] in ("exam", "assignment")]
        self.fields["category"].initial = "exam"
        self.fields["subject"].required = True
