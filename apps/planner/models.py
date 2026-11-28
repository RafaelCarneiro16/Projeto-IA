from datetime import date, datetime

from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import OwnedModel
from .style import QUESTION_BY_ID, QUESTION_KEYS, validate_answer

MIN_WINDOW_MINUTES = 15


class AvailabilityWindow(OwnedModel):
    """Uma janela semanal de tempo em que o estudante pode estudar (várias por dia são permitidas)."""

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Segunda-feira"
        TUESDAY = 1, "Terça-feira"
        WEDNESDAY = 2, "Quarta-feira"
        THURSDAY = 3, "Quinta-feira"
        FRIDAY = 4, "Sexta-feira"
        SATURDAY = 5, "Sábado"
        SUNDAY = 6, "Domingo"

    weekday = models.PositiveSmallIntegerField("dia da semana", choices=Weekday.choices)
    start_time = models.TimeField("das")
    end_time = models.TimeField("até")

    class Meta:
        ordering = ("weekday", "start_time")
        verbose_name = "janela de disponibilidade"
        verbose_name_plural = "janelas de disponibilidade"
        indexes = [models.Index(fields=["user", "weekday"], name="planner_window_user_day_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(weekday__gte=0, weekday__lte=6), name="planner_window_valid_weekday"),
            models.CheckConstraint(condition=models.Q(end_time__gt=models.F("start_time")), name="planner_window_valid_times"),
        ]

    @property
    def duration_minutes(self):
        start = datetime.combine(date.min, self.start_time)
        end = datetime.combine(date.min, self.end_time)
        return int((end - start).total_seconds() // 60)

    def clean(self):
        super().clean()
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError({"end_time": "O fim deve ser posterior ao início."})
            if self.duration_minutes < MIN_WINDOW_MINUTES:
                raise ValidationError({"end_time": f"Use janelas de pelo menos {MIN_WINDOW_MINUTES} minutos."})

    def __str__(self):
        return f"{self.get_weekday_display()} {self.start_time:%H:%M}-{self.end_time:%H:%M}"


class StudyStyleAnswer(OwnedModel):
    """A stable option code or list of codes from the scientific-base questionnaire."""

    question_key = models.CharField("pergunta", max_length=30)
    value = models.JSONField("resposta")

    class Meta:
        ordering = ("question_key",)
        verbose_name = "resposta do questionário de estilo"
        verbose_name_plural = "respostas do questionário de estilo"
        constraints = [
            models.UniqueConstraint(fields=("user", "question_key"), name="planner_style_answer_unique"),
        ]

    def clean(self):
        super().clean()
        if self.question_key.startswith("legacy_"):
            if type(self.value) is not int or not 1 <= self.value <= 5:
                raise ValidationError({"value": "Resposta histórica inválida."})
        elif self.question_key not in QUESTION_KEYS or not validate_answer(
            QUESTION_BY_ID[self.question_key], self.value
        ):
            raise ValidationError({"question_key": "Pergunta ou resposta desconhecida."})

    def __str__(self):
        return f"{self.question_key}: {self.value}"
