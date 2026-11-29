"""Explicit user operations; one calendar record and one linked plan task."""
from datetime import datetime,timedelta
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.accounts.models import User
from .models import Event,ExecutionRecord,ActivityChecklist
UNSET=object()

def snapshot(event):
    return dict(status=event.status,start=event.start.isoformat(),end=event.end.isoformat(),actual_minutes=event.actual_minutes,
                difficulty=event.difficulty_note,learning_perception=event.learning_perception)

def version_check(event,version):
    if version and version!=event.updated_at.isoformat():raise ValidationError('A atividade mudou em outra aba. Recarregue antes de continuar.')

@transaction.atomic
def set_status(user,event_id,status,actual_minutes=UNSET,difficulty=None,perception=None,version=None):
    User.objects.select_for_update().get(pk=user.pk)
    event=Event.objects.select_for_update().get(pk=event_id,user=user)
    version_check(event,version)
    if not event.can_execute:raise ValidationError('Compromissos fixos não precisam de conclusão.')
    if status not in dict(Event.Status.choices):raise ValidationError('Situação inválida.')
    before=snapshot(event);event.status=status
    if actual_minutes is not UNSET:event.actual_minutes=actual_minutes
    if difficulty is not None:event.difficulty_note=difficulty
    if perception is not None:event.learning_perception=perception
    event.save()
    if before!=snapshot(event):ExecutionRecord.objects.create(user=user,event=event,task=event.study_task,action='execution',before=before,after=snapshot(event))
    return event

@transaction.atomic
def move_event(user,event_id,start,end,version=None,allow_overlap=False):
    User.objects.select_for_update().get(pk=user.pk)
    event=Event.objects.select_for_update().get(pk=event_id,user=user)
    version_check(event,version)
    if event.routine_series_id or event.source=='planner' or not event.flexible:raise ValidationError('Este compromisso é fixo ou pertence ao planejador. Edite a série ou solicite replanejamento.')
    if event.status=='done':raise ValidationError('Reabra a atividade antes de reagendar uma conclusão registrada.')
    if not start or not end or end<=start:raise ValidationError('Informe horários válidos.')
    if not allow_overlap and Event.objects.filter(user=user,start__lt=end,end__gt=start).exclude(pk=event.pk).exists():raise ValidationError('Há um conflito neste horário. Escolha outro período.')
    before=snapshot(event);event.start=start;event.end=end;event.status='deferred' if event.can_execute else 'planned';event.save()
    ExecutionRecord.objects.create(user=user,event=event,task=event.study_task,action='reschedule',before=before,after=snapshot(event))
    return event

@transaction.atomic
def checklist_status(user,item_id,completed):
    User.objects.select_for_update().get(pk=user.pk)
    item=ActivityChecklist.objects.select_for_update().get(pk=item_id,user=user,event__user=user)
    if item.completed!=completed:
        item.completed=completed;item.save(update_fields=['completed','updated_at'])
        ExecutionRecord.objects.create(user=user,event=item.event,task=item.event.study_task,action='checklist',before={'completed':not completed},after={'item_id':item.pk,'completed':completed})
    return item

@transaction.atomic
def task_status(user,task,status):
    from apps.study_plans.models import StudyTask
    User.objects.select_for_update().get(pk=user.pk)
    task=StudyTask.objects.select_for_update().get(pk=task.pk,user=user)
    event=Event.objects.filter(user=user,study_task=task).first()
    if event:return set_status(user,event.pk,status)
    before={'completed':task.completed,'status':task.execution_state}
    task.completed=status=='done';task.execution_state=status;task.save()
    after={'completed':task.completed,'status':task.execution_state}
    if before!=after:ExecutionRecord.objects.create(user=user,task=task,action='task_execution',before=before,after=after)
    return task

def available_intervals(user,day):
    """Subtract busy time only from availability explicitly declared by the user."""
    from apps.planner.models import AvailabilityWindow
    windows=AvailabilityWindow.objects.filter(user=user,weekday=day.weekday())
    result=[]
    for w in windows:
        start=timezone.make_aware(datetime.combine(day,w.start_time));end=timezone.make_aware(datetime.combine(day,w.end_time))
        pieces=[(start,end)]
        for event in Event.objects.filter(user=user,start__lt=end,end__gt=start):
            next_pieces=[]
            for left,right in pieces:
                if event.end<=left or event.start>=right:next_pieces.append((left,right));continue
                if left<event.start:next_pieces.append((left,min(event.start,right)))
                if event.end<right:next_pieces.append((max(event.end,left),right))
            pieces=next_pieces
        result.extend(pieces)
    return result
