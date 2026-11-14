from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import OwnedModel


class Event(OwnedModel):
    class Category(models.TextChoices):
        STUDY = "study", "Sessão de estudo"
        EXAM = "exam", "Prova / avaliação"
        ASSIGNMENT = "assignment", "Trabalho / entrega"
        CLASS = "class", "Aula"
        PERSONAL = "personal", "Compromisso pessoal"

    title = models.CharField("título", max_length=180)
    description = models.TextField("descrição", max_length=4000, blank=True)
    start = models.DateTimeField("início")
    end = models.DateTimeField("término")
    all_day = models.BooleanField("dia inteiro", default=False, help_text="Para dia inteiro, informe início à meia-noite e término à meia-noite do dia seguinte.")
    category = models.CharField("categoria", max_length=20, choices=Category.choices, default=Category.STUDY)
    subject = models.ForeignKey("academics.Subject", on_delete=models.SET_NULL, null=True, blank=True, related_name="events", verbose_name="disciplina")
    owned_relations = ("subject",)

    class Meta:
        ordering = ("start",)
        verbose_name = "evento"
        indexes = [models.Index(fields=["user", "start"], name="calendar_user_start_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(end__gt=models.F("start")), name="calendar_event_valid_times"),
            models.CheckConstraint(condition=models.Q(category__in=["study", "exam", "assignment", "class", "personal"]), name="calendar_event_valid_category"),
        ]

    def clean(self):
        super().clean()
        if self.start and self.end and self.end <= self.start:
            raise ValidationError({"end": "O término deve ser posterior ao início."})
        if self.all_day and self.start and self.end:
            from django.utils import timezone
            if any(timezone.localtime(value).time().isoformat() != "00:00:00" for value in (self.start, self.end)):
                raise ValidationError({"all_day": "Eventos de dia inteiro devem começar e terminar à meia-noite."})

    def __str__(self):
        return self.title
