from django.core.exceptions import ValidationError
from django.db import models
from apps.core.models import OwnedModel


class RoutineCommitment(OwnedModel):
    KINDS = [('work', 'Trabalho'), ('class', 'Aulas'), ('commute', 'Deslocamento'), ('sleep', 'Sono'),
             ('meal', 'Alimentação'), ('exercise', 'Atividade física'), ('rest', 'Descanso'), ('personal', 'Pessoal')]
    title = models.CharField('compromisso', max_length=180)
    kind = models.CharField('categoria', max_length=20, choices=KINDS, default='personal')
    weekdays = models.JSONField('dias da semana')
    start_time = models.TimeField('início')
    end_time = models.TimeField('término')
    start_date = models.DateField('a partir de')
    end_date = models.DateField('até')
    origin = models.CharField(max_length=20, default='manual', editable=False)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['start_time', 'title']

    def clean(self):
        super().clean()
        if not isinstance(self.weekdays, list) or not self.weekdays or any(type(d) is not int or not 0 <= d <= 6 for d in self.weekdays) or len(set(self.weekdays)) != len(self.weekdays):
            raise ValidationError({'weekdays': 'Selecione os dias da semana.'})
        if self.start_time and self.end_time and self.start_time == self.end_time:
            raise ValidationError({'end_time': 'Início e término não podem ser iguais.'})
        if self.start_date and self.end_date and not 0 <= (self.end_date - self.start_date).days <= 366:
            raise ValidationError({'end_date': 'Escolha um período de até um ano, posterior ao início.'})

    def __str__(self):
        return self.title


class RoutineException(models.Model):
    series = models.ForeignKey(RoutineCommitment, on_delete=models.CASCADE, related_name='exceptions')
    date = models.DateField()
    class Meta:
        constraints = [models.UniqueConstraint(fields=['series', 'date'], name='routine_exception_unique')]


class RoutineDraft(OwnedModel):
    history = models.JSONField(default=list, blank=True)
    proposal = models.JSONField(default=list, blank=True)
    questions = models.JSONField(default=list, blank=True)
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=15, default='draft')
    retain_description = models.BooleanField(default=False)
    original_description = models.TextField(max_length=4000, blank=True)
