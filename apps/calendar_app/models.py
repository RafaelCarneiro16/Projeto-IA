from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import OwnedModel


class Event(OwnedModel):
    actual_started_at=models.DateTimeField(null=True,blank=True)
    request_key=models.UUIDField(null=True,blank=True,editable=False)
    class Category(models.TextChoices):
        STUDY = "study", "Sessão de estudo"
        BREAK = "break", "Pausa"
        EXAM = "exam", "Prova / avaliação"
        ASSIGNMENT = "assignment", "Trabalho / entrega"
        CLASS = "class", "Aula"
        PERSONAL = "personal", "Compromisso pessoal"
        TASK = "task", "Tarefa"

    class Status(models.TextChoices):
        PLANNED = "planned", "Planejado"
        DONE = "done", "Cumprido"
        MISSED = "missed", "Não cumprido"
        PARTIAL = 'partial', 'Parcialmente concluído'
        DEFERRED = 'deferred', 'Adiado'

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
    routine_series = models.ForeignKey('calendar_app.RoutineCommitment', on_delete=models.SET_NULL, null=True, blank=True, related_name='occurrences')
    routine_date = models.DateField(null=True, blank=True)
    routine_override = models.BooleanField(default=False)
    executable = models.BooleanField('atividade com conclusão',default=False)
    flexible = models.BooleanField('horário flexível',default=False)
    priority = models.PositiveSmallIntegerField('prioridade',choices=[(1,'Alta'),(2,'Normal'),(3,'Baixa')],default=2)
    actual_minutes = models.PositiveSmallIntegerField('tempo realizado (minutos)',null=True,blank=True,validators=[MaxValueValidator(1440)])
    difficulty_note = models.CharField('dificuldades relatadas',max_length=1000,blank=True)
    learning_perception = models.CharField('percepção de aprendizagem',max_length=20,blank=True,choices=[('initial','Ainda tenho dúvidas'),('developing','Estou avançando'),('confident','Sinto segurança para praticar')])
    study_task = models.OneToOneField('study_plans.StudyTask',on_delete=models.CASCADE,null=True,blank=True,related_name='scheduled_event',verbose_name='atividade do plano')
    class_subject = models.ForeignKey(
        "academics.Subject", on_delete=models.CASCADE, null=True, blank=True,
        related_name="generated_classes", editable=False,
    )
    owned_relations = ("subject", "routine_series", 'study_task', "class_subject")

    class Meta:
        ordering = ("start",)
        verbose_name = "evento"
        indexes = [models.Index(fields=["user", "start"], name="calendar_user_start_idx")]
        constraints = [
            models.UniqueConstraint(fields=['user','request_key'],name='calendar_activity_request_unique'),
            models.UniqueConstraint(fields=['routine_series', 'routine_date'], name='routine_occurrence_unique'),
            models.CheckConstraint(condition=models.Q(end__gt=models.F("start")), name="calendar_event_valid_times"),
            models.CheckConstraint(condition=models.Q(category__in=["study", "break", "exam", "assignment", "class", "personal",'task']), name="calendar_event_valid_category"),
            models.CheckConstraint(condition=models.Q(weight__isnull=True) | models.Q(weight__gte=1, weight__lte=100), name="calendar_event_valid_weight"),
            models.CheckConstraint(condition=models.Q(weight__isnull=True) | models.Q(category__in=["exam", "assignment"]), name="calendar_event_weight_only_assessments"),
            models.CheckConstraint(condition=models.Q(status__in=["planned", "done", "missed",'partial','deferred']), name="calendar_event_valid_status"),
            models.CheckConstraint(condition=models.Q(status="planned") | models.Q(category__in=['study','task']) | models.Q(executable=True), name="calendar_event_status_only_study"),
            models.CheckConstraint(condition=models.Q(priority__gte=1,priority__lte=3),name='calendar_event_priority_range'),
            models.CheckConstraint(condition=models.Q(source__in=["manual", "planner"]), name="calendar_event_valid_source"),
        ]

    def clean(self):
        super().clean()
        if self.start and self.end and self.end <= self.start:
            raise ValidationError({"end": "O término deve ser posterior ao início."})
        if self.weight is not None and self.category not in (self.Category.EXAM, self.Category.ASSIGNMENT):
            raise ValidationError({"weight": "O peso só se aplica a provas e trabalhos."})
        if self.status != self.Status.PLANNED and not self.can_execute:
            raise ValidationError({"status": "A situação só se aplica a sessões de estudo."})
        if self.all_day and self.start and self.end:
            from django.utils import timezone
            if any(timezone.localtime(value).time().isoformat() != "00:00:00" for value in (self.start, self.end)):
                raise ValidationError({"all_day": "Eventos de dia inteiro devem começar e terminar à meia-noite."})
        if self.study_task_id and self.start and self.end:
            from django.utils import timezone
            from datetime import timedelta
            plan=self.study_task.plan
            if timezone.localtime(self.start).date()<plan.start_date or timezone.localtime(self.end-timedelta(microseconds=1)).date()>plan.deadline:
                raise ValidationError({'end':'O horário precisa estar dentro do período do plano.'})
            if self.study_task.due_date and timezone.localtime(self.end-timedelta(microseconds=1)).date()>self.study_task.due_date:
                raise ValidationError({'end':'O horário ultrapassa o prazo desta atividade do plano.'})

    @property
    def can_execute(self):return self.category in ('study','task') or self.executable

    @property
    def display_category(self):return self.routine_series.get_kind_display() if self.routine_series_id else self.get_category_display()

    @property
    def display_description(self):
        if self.source!='planner':return self.description
        import re
        return re.sub(r'^Planejamento ELEVA confirmado\. Proposta [^.]+\.\s*','',self.description)

    @property
    def planned_minutes(self):return int((self.end-self.start).total_seconds()/60)

    def save(self,*args,**kwargs):
        from django.db import transaction
        from django.utils import timezone
        from apps.study_plans.models import StudyTask
        with transaction.atomic():
            result=super().save(*args,**kwargs)
            if self.study_task_id:
                StudyTask.objects.filter(pk=self.study_task_id,user_id=self.user_id).update(completed=self.status=='done',execution_state=self.status,title=self.title,updated_at=timezone.now())
                from apps.study_plans.models import DailyGoal
                DailyGoal.objects.filter(task_id=self.study_task_id,user_id=self.user_id).update(date=timezone.localdate(self.start))
            if self.category in ('exam','assignment'):
                from apps.assistant.demands import record_event_demand
                record_event_demand(self)
            return result

    def __str__(self):
        return self.title

    def delete(self,*args,**kwargs):
        from django.db import transaction
        from apps.assistant.models import LearningDemand
        from apps.study_plans.models import StudyTask
        from .learning_models import ReviewRecommendation
        with transaction.atomic():
            ReviewRecommendation.objects.filter(user_id=self.user_id,event=self).update(status='dismissed')
            LearningDemand.objects.filter(user_id=self.user_id,source_event=self,plans__isnull=True).update(status='cancelled')
            result = super().delete(*args,**kwargs)
            if self.study_task_id:
                task_count, task_details = StudyTask.objects.filter(
                    pk=self.study_task_id, user_id=self.user_id,
                ).delete()
                count, details = result
                for model, deleted in task_details.items():
                    details[model] = details.get(model, 0) + deleted
                return count + task_count, details
            return result


from .routine_models import RoutineCommitment, RoutineDraft, RoutineException  # noqa: E402,F401


class ActivityChecklist(OwnedModel):
    event=models.ForeignKey(Event,on_delete=models.CASCADE,related_name='checklist')
    title=models.CharField('etapa',max_length=180)
    completed=models.BooleanField(default=False)
    position=models.PositiveSmallIntegerField(default=0)
    owned_relations=('event',)
    class Meta:ordering=['position','pk']


class ExecutionRecord(OwnedModel):
    event=models.ForeignKey(Event,on_delete=models.SET_NULL,null=True,blank=True,related_name='execution_records')
    task=models.ForeignKey('study_plans.StudyTask',on_delete=models.SET_NULL,null=True,blank=True,related_name='execution_records')
    action=models.CharField(max_length=30)
    before=models.JSONField(default=dict,blank=True)
    after=models.JSONField(default=dict,blank=True)
    provenance=models.CharField(max_length=30,default='user_report')
    owned_relations=('event','task')
    class Meta:ordering=['-created_at']


class ReplanningRequest(OwnedModel):
    plan=models.ForeignKey('study_plans.StudyPlan',on_delete=models.CASCADE,related_name='replanning_requests',null=True,blank=True)
    event=models.ForeignKey(Event,on_delete=models.SET_NULL,null=True,blank=True,related_name='replanning_requests')
    reason=models.CharField('o que precisa mudar?',max_length=1000)
    status=models.CharField(max_length=20,default='pending',choices=[('pending','Aguardando revisão'),('resolved','Revisado pelo usuário')])
    owned_relations=('plan','event')


from .learning_models import ClassReflection,ReviewRecommendation,ReviewAttempt  # noqa: E402,F401
