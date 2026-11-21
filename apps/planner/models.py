from datetime import date, datetime

from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import OwnedModel
from .style import QUESTION_KEYS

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
    """Uma resposta (1-5) do questionário de estilo, por usuário e pergunta."""

    class Likert(models.IntegerChoices):
        STRONGLY_DISAGREE = 1, "Discordo totalmente"
        DISAGREE = 2, "Discordo"
        NEUTRAL = 3, "Neutro"
        AGREE = 4, "Concordo"
        STRONGLY_AGREE = 5, "Concordo totalmente"

    question_key = models.CharField("pergunta", max_length=30)
    value = models.PositiveSmallIntegerField("resposta", choices=Likert.choices)

    class Meta:
        ordering = ("question_key",)
        verbose_name = "resposta do questionário de estilo"
        verbose_name_plural = "respostas do questionário de estilo"
        constraints = [
            models.UniqueConstraint(fields=("user", "question_key"), name="planner_style_answer_unique"),
            models.CheckConstraint(
                condition=models.Q(value__gte=1, value__lte=5),
                name="planner_style_answer_valid_value",
            ),
        ]

    def clean(self):
        super().clean()
        if self.question_key not in QUESTION_KEYS:
            raise ValidationError({"question_key": "Pergunta desconhecida."})

    def __str__(self):
        return f"{self.question_key}: {self.value}"
