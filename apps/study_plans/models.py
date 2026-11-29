from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import OwnedModel


class StudyPlan(OwnedModel):
    demand=models.ForeignKey('assistant.LearningDemand',null=True,blank=True,on_delete=models.SET_NULL,related_name='plans')
    education=models.ForeignKey('academics.EducationEnrollment',on_delete=models.SET_NULL,null=True,blank=True,verbose_name='formação')
    source_proposal=models.OneToOneField('assistant.PlanProposal',on_delete=models.SET_NULL,null=True,blank=True,related_name='study_plan')
    owned_relations=('education','demand')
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

    def save(self,*args,**kwargs):
        from django.db import transaction
        from apps.assistant.demands import record_plan_demand
        from apps.assistant.models import LearningDemand
        with transaction.atomic():
            if not self.demand_id and self.source_proposal_id and self.source_proposal.demand_id:
                self.demand=self.source_proposal.demand
            result=super().save(*args,**kwargs)
            if not self.demand_id:
                self.demand=record_plan_demand(self)
                super().save(update_fields=['demand','updated_at'])
            if not StudyPlan.objects.filter(demand_id=self.demand_id,created_at__gt=self.created_at).exclude(pk=self.pk).exists():
                updates={'deadline':self.deadline}
                if self.status in ('active','completed'):updates['status']=self.status
                LearningDemand.objects.filter(pk=self.demand_id,user_id=self.user_id).update(**updates)
            return result


class DailyGoal(OwnedModel):
    task = models.OneToOneField('StudyTask',on_delete=models.CASCADE,related_name='daily_goal')
    date = models.DateField('dia da meta')
    owned_relations=('task',)


class StudyTask(OwnedModel):
    execution_state=models.CharField(max_length=10,default='planned',choices=[('planned','Planejada'),('done','Concluída'),('partial','Parcial'),('deferred','Adiada'),('missed','Não cumprida')])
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
            if self.pk:
                from apps.calendar_app.models import Event
                from datetime import timedelta
                event=Event.objects.filter(study_task=self).first()
                if event and timezone.localdate(event.end-timedelta(microseconds=1))>self.due_date:
                    raise ValidationError({'due_date':'A sessão agendada ultrapassa este prazo. Ajuste o horário na agenda primeiro.'})

    def __str__(self):
        return self.title

    def save(self,*args,**kwargs):
        from django.db import transaction
        from apps.calendar_app.models import Event
        if self.completed:self.execution_state='done'
        elif self.execution_state=='done':self.execution_state='planned'
        if kwargs.get('update_fields') and 'completed' in kwargs['update_fields']:
            kwargs['update_fields']=set(kwargs['update_fields'])|{'execution_state'}
        with transaction.atomic():
            result=super().save(*args,**kwargs)
            Event.objects.filter(study_task=self,user_id=self.user_id).update(status=self.execution_state,title=self.title,updated_at=timezone.now())
            linked=Event.objects.filter(study_task=self,user_id=self.user_id).first()
            goal_date=timezone.localdate(linked.start) if linked else self.due_date
            if goal_date:DailyGoal.objects.filter(task_id=self.pk,user_id=self.user_id).update(date=goal_date)
            return result
