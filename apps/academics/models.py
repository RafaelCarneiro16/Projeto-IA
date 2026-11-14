from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import OwnedModel


class Semester(OwnedModel):
    name = models.CharField("nome do período", max_length=120)
    start_date = models.DateField("início", default=timezone.localdate)
    end_date = models.DateField("término")

    class Meta:
        ordering = ("-start_date", "name")
        verbose_name = "período letivo"
        constraints = [models.CheckConstraint(condition=models.Q(end_date__gte=models.F("start_date")), name="academics_semester_valid_dates")]

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "O término deve ser igual ou posterior ao início."})

    def __str__(self):
        return self.name


class Subject(OwnedModel):
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="subjects", verbose_name="período")
    name = models.CharField("disciplina", max_length=140)
    teacher = models.CharField("professor(a)", max_length=140, blank=True)
    schedule = models.CharField("dias e horários", max_length=200, blank=True)
    location = models.CharField("sala ou local", max_length=140, blank=True)
    notes = models.TextField("anotações", max_length=4000, blank=True)
    owned_relations = ("semester",)

    class Meta:
        ordering = ("name",)
        verbose_name = "disciplina"

    def __str__(self):
        return self.name
