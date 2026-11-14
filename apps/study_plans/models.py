from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import OwnedModel


class StudyPlan(OwnedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Em andamento"
        PAUSED = "paused", "Pausado"
        COMPLETED = "completed", "Concluído"

    class Goal(models.TextChoices):
        ENEM = "enem", "ENEM / vestibular"
        PUBLIC_EXAM = "public_exam", "Concurso público"
        CERTIFICATION = "certification", "Certificação"
        INDEPENDENT = "independent", "Estudo independente"
        OTHER = "other", "Outro objetivo"

    name = models.CharField("nome do plano", max_length=160)
    objective = models.TextField("objetivo", max_length=3000)
    goal_type = models.CharField("tipo de objetivo", max_length=20, choices=Goal.choices, default=Goal.INDEPENDENT)
    start_date = models.DateField("data inicial", default=timezone.localdate)
    deadline = models.DateField("prazo")
    status = models.CharField("status", max_length=12, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ("deadline", "name")
        verbose_name = "plano de estudo"
        constraints = [
            models.CheckConstraint(condition=models.Q(deadline__gte=models.F("start_date")), name="plans_valid_dates"),
            models.CheckConstraint(condition=models.Q(status__in=["active", "paused", "completed"]), name="plans_valid_status"),
        ]

    def clean(self):
        super().clean()
        if self.start_date and self.deadline and self.deadline < self.start_date:
            raise ValidationError({"deadline": "O prazo deve ser igual ou posterior à data inicial."})
        if self.pk and self.start_date and self.deadline:
            if self.tasks.filter(models.Q(due_date__lt=self.start_date) | models.Q(due_date__gt=self.deadline)).exists():
                raise ValidationError({"deadline": "Existem atividades fora destas datas. Ajuste os prazos das atividades primeiro."})

    @property
    def progress(self):
        tasks = list(self.tasks.all())
        return round(100 * sum(task.completed for task in tasks) / len(tasks)) if tasks else 0

    def __str__(self):
        return self.name


class StudyTask(OwnedModel):
    plan = models.ForeignKey(StudyPlan, on_delete=models.CASCADE, related_name="tasks", verbose_name="plano")
    title = models.CharField("atividade", max_length=180)
    due_date = models.DateField("prazo da atividade", null=True, blank=True)
    completed = models.BooleanField("concluída", default=False)
    owned_relations = ("plan",)

    class Meta:
        ordering = ("completed", "due_date", "created_at")
        verbose_name = "atividade de estudo"

    def clean(self):
        super().clean()
        if self.due_date and self.plan_id:
            if not self.plan.start_date <= self.due_date <= self.plan.deadline:
                raise ValidationError({"due_date": "O prazo deve estar dentro das datas do plano."})

    def __str__(self):
        return self.title
