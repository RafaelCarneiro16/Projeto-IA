from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseModelFormSet, modelformset_factory

from apps.core.forms import OwnedModelForm
from .availability import Slot, find_overlaps
from .models import AvailabilityWindow
from .style import QUESTIONS, SCALE_MAX, SCALE_MIN


class AvailabilityWindowForm(OwnedModelForm):
    class Meta:
        model = AvailabilityWindow
        fields = ("weekday", "start_time", "end_time")
        widgets = {
            "start_time": forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
            "end_time": forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
        }


class BaseAvailabilityFormSet(BaseModelFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        owned_ids = {str(pk) for pk in self.get_queryset().values_list("pk", flat=True)}
        initial_count = self.initial_form_count()
        if initial_count != len(owned_ids):
            raise ValidationError("A rotina mudou em outra aba. Recarregue a página e tente novamente.")
        submitted_ids = set()
        for index in range(self.total_form_count()):
            object_id = self.data.get(f"{self.add_prefix(index)}-id")
            if not object_id:
                continue
            if index >= initial_count or object_id not in owned_ids or object_id in submitted_ids:
                raise ValidationError("Um horário enviado não pertence à sua rotina. Recarregue a página.")
            submitted_ids.add(object_id)
        if submitted_ids != owned_ids:
            raise ValidationError("Um horário da rotina não foi enviado. Recarregue a página.")

        slots = []
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or self._should_delete_form(form):
                continue
            slots.append(Slot(data["weekday"], data["start_time"], data["end_time"]))
        if find_overlaps(slots):
            raise ValidationError("Há horários sobrepostos no mesmo dia. Ajuste ou remova um deles.")


AvailabilityFormSet = modelformset_factory(
    AvailabilityWindow, form=AvailabilityWindowForm, formset=BaseAvailabilityFormSet,
    extra=3, can_delete=True,
)


class StudyStyleForm(forms.Form):
    """Uma opção obrigatória de 1 a 5 para cada pergunta."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [(str(number), str(number)) for number in range(SCALE_MIN, SCALE_MAX + 1)]
        for question in QUESTIONS:
            self.fields[question.key] = forms.ChoiceField(
                label=question.text,
                choices=choices,
                widget=forms.RadioSelect,
                error_messages={
                    "required": "Escolha uma opção.",
                    "invalid_choice": "Escolha uma opção de 1 a 5.",
                },
            )

    def cleaned_values(self):
        return {question.key: int(self.cleaned_data[question.key]) for question in QUESTIONS}
