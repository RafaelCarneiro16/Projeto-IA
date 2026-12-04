import re
from datetime import time

from django import forms
from django.db import transaction

from apps.accounts.models import User
from apps.core.forms import OwnedModelForm
from .class_schedule import sync_classes
from .models import Semester, Subject


class SemesterForm(OwnedModelForm):
    class Meta:
        model = Semester
        fields = ("name", "education", "start_date", "end_date")

    @transaction.atomic
    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        User.objects.select_for_update().get(pk=self.instance.user_id)
        semester = super().save()
        for subject in semester.subjects.exclude(class_times={}):
            sync_classes(subject, semester)
        return semester


class SubjectForm(OwnedModelForm):
    class Meta:
        model = Subject
        fields = ("semester", "name", "teacher", "schedule", "location", "difficulty", "notes")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["difficulty"].required = False
        if self.instance.schedule:
            self.fields["schedule"].label = "Horário anterior (texto livre)"
            self.fields["schedule"].help_text = "Para criar os blocos na agenda, preencha os dias abaixo."
        else:
            self.fields.pop("schedule")
        for index, day in enumerate(Subject.WEEKDAYS):
            self.fields[f"class_times_{index}"] = forms.CharField(
                label=f"Aulas de {day.lower()}", required=False, max_length=100,
                widget=forms.TextInput(attrs={"placeholder": "08:00–09:40"}),
                help_text="Use início–fim. Separe vários horários por vírgula." if index == 0 else "",
                initial=", ".join(f"{start}–{end}" for start, end in self.instance.class_times.get(str(index), [])),
            )

    def clean(self):
        cleaned = super().clean()
        class_times = {}
        for index in range(len(Subject.WEEKDAYS)):
            field = f"class_times_{index}"
            value = cleaned.get(field)
            if not value:
                continue
            try:
                intervals = []
                for interval in value.split(","):
                    match = re.fullmatch(r"\s*(\d{1,2}:\d{2})\s*[-–]\s*(\d{1,2}:\d{2})\s*", interval)
                    if not match:
                        raise ValueError
                    start, end = (time.fromisoformat(clock.zfill(5)) for clock in match.groups())
                    if end <= start:
                        raise ValueError
                    intervals.append((start, end))
            except ValueError:
                self.add_error(field, "Informe horários válidos, como 08:00–09:40, com término após o início.")
                continue
            intervals.sort()
            if any(previous[1] > current[0] for previous, current in zip(intervals, intervals[1:])):
                self.add_error(field, "Os horários de aula deste dia não podem se sobrepor.")
                continue
            class_times[str(index)] = [[start.isoformat(timespec="minutes"), end.isoformat(timespec="minutes")]
                                       for start, end in intervals]
        self.instance.class_times = class_times
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        User.objects.select_for_update().get(pk=self.instance.user_id)
        subject = super().save()
        sync_classes(subject, Semester.objects.get(pk=subject.semester_id))
        return subject
