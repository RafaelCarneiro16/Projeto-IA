"""Link confirmed scheduling proposals to the existing plan module, idempotently."""
from datetime import timedelta,datetime
from django.db import transaction
from django.utils import timezone
from .models import StudyPlan,StudyTask

@transaction.atomic
def attach_confirmed_proposal(proposal):
    from apps.assistant.models import PlanProposal
    from apps.calendar_app.models import ActivityChecklist
    proposal=PlanProposal.objects.select_for_update().select_related('conversation').get(pk=proposal.pk)
    if proposal.status not in ('confirmed','replaced'):return None
    user=proposal.conversation.user
    events=list(proposal.events.filter(user=user,category='study').order_by('start'))
    if not events:return None
    start=min(timezone.localdate(e.start) for e in events);deadline=max(timezone.localdate(e.end-timedelta(microseconds=1)) for e in events)
    from django.utils.dateparse import parse_date
    raw=proposal.data.get('facts',{}).get('deadline')
    try:deadline=max(deadline,parse_date(raw) or deadline)
    except (ValueError,TypeError):pass
    plan,_=StudyPlan.objects.get_or_create(source_proposal=proposal,defaults={'user':user,'name':proposal.objective[:160],
        'objective':proposal.objective,'start_date':start,'deadline':deadline,'goal_type':'other','demand':proposal.demand,'status':'paused' if proposal.status=='replaced' else 'active'})
    sessions={datetime.fromisoformat(s['start']):s for s in proposal.data.get('sessions',[]) if isinstance(s,dict) and s.get('start')}
    for event in events:
        if event.study_task_id:continue
        task=StudyTask.objects.create(user=user,plan=plan,title=event.title,due_date=timezone.localdate(event.start),completed=event.status=='done',execution_state=event.status)
        event.study_task=task;event.save(update_fields=['study_task','updated_at'])
        session=sessions.get(event.start,{})
        for i,step in enumerate(session.get('material_steps',[])[:30]):
            if isinstance(step,dict) and step.get('title'):ActivityChecklist.objects.create(user=user,event=event,title=str(step['title'])[:180],position=i)
    from .models import DailyGoal
    for task in plan.tasks.filter(user=user):
        if task.due_date:DailyGoal.objects.get_or_create(user=user,task=task,defaults={'date':task.due_date})
    return plan
