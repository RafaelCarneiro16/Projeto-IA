from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import OwnedModel


class Event(OwnedModel):
    class Category(models.TextChoices):
        STUDY = "study", "Sessão de estudo"
        BREAK = "break", "Pausa"
        EXAM = "exam", "Prova / avaliação"
        ASSIGNMENT = "assignment", "Trabalho / entrega"
        CLASS = "class", "Aula"
        PERSONAL = "personal", "Compromisso pessoal"

    class Status(models.TextChoices):
        PLANNED = "planned", "Planejado"
        DONE = "done", "Cumprido"
        MISSED = "missed", "Não cumprido"

    class Source(models.TextChoices):
        MANUAL = "manual", "Manual"
        PLANNER = "planner", "Gerado pelo planejador"

    title = models.CharField("título", max_length=180)
    description = models.TextField("descrição", max_length=4000, blank=True)
    start = models.DateTimeField("início")
    end = models.DateTimeField("término")
    all_day = models.BooleanField("dia inteiro", default=False, help_text="Para dia inteiro, informe início à meia-noite e término à meia-noite do dia seguinte.")
    category = models.CharField("categoria", max_length=20, choices=Category.choices, default=Category.STUDY)
    subject = models.ForeignKey("academics.Subject", on_delete=models.SET_NULL, null=True, blank=True, related_name="events", verbose_name="disciplina")
    weight = models.PositiveSmallIntegerField(
        "peso na nota (%)",
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text="Opcional. Ajuda o planejador a priorizar provas mais importantes.",
    )
    status = models.CharField(
        "situação",
        max_length=10,
        choices=Status.choices,
        default=Status.PLANNED,
        help_text="Para sessões de estudo: marque se foi cumprida.",
    )
    source = models.CharField(
        "origem", max_length=10, choices=Source.choices, default=Source.MANUAL, editable=False,
    )
    owned_relations = ("subject",)

    class Meta:
        ordering = ("start",)
        verbose_name = "evento"
        indexes = [models.Index(fields=["user", "start"], name="calendar_user_start_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(end__gt=models.F("start")), name="calendar_event_valid_times"),
            models.CheckConstraint(condition=models.Q(category__in=["study", "break", "exam", "assignment", "class", "personal"]), name="calendar_event_valid_category"),
            models.CheckConstraint(condition=models.Q(weight__isnull=True) | models.Q(weight__gte=1, weight__lte=100), name="calendar_event_valid_weight"),
            models.CheckConstraint(condition=models.Q(weight__isnull=True) | models.Q(category__in=["exam", "assignment"]), name="calendar_event_weight_only_assessments"),
            models.CheckConstraint(condition=models.Q(status__in=["planned", "done", "missed"]), name="calendar_event_valid_status"),
            models.CheckConstraint(condition=models.Q(status="planned") | models.Q(category="study"), name="calendar_event_status_only_study"),
            models.CheckConstraint(condition=models.Q(source__in=["manual", "planner"]), name="calendar_event_valid_source"),
        ]

    def clean(self):
        super().clean()
        if self.start and self.end and self.end <= self.start:
            raise ValidationError({"end": "O término deve ser posterior ao início."})
        if self.weight is not None and self.category not in (self.Category.EXAM, self.Category.ASSIGNMENT):
            raise ValidationError({"weight": "O peso só se aplica a provas e trabalhos."})
        if self.status != self.Status.PLANNED and self.category != self.Category.STUDY:
            raise ValidationError({"status": "A situação só se aplica a sessões de estudo."})
        if self.all_day and self.start and self.end:
            from django.utils import timezone
            if any(timezone.localtime(value).time().isoformat() != "00:00:00" for value in (self.start, self.end)):
                raise ValidationError({"all_day": "Eventos de dia inteiro devem começar e terminar à meia-noite."})

    def __str__(self):
        return self.title
