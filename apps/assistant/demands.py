"""One demand across previews, sessions and replans; awareness is never inferred."""
import hashlib
from datetime import date
from django.db import transaction
from django.utils import timezone
from .models import LearningDemand
from .intents import normalize


@transaction.atomic
def record_demand(conversation,data,previous=None,registered_at=None):
    facts=data['facts']
    key=hashlib.sha256((str(conversation.pk)+':'+normalize(facts['objective'])).encode()).hexdigest()
    demand=previous.demand if previous and previous.demand_id else None
    source=facts.get('deadline_source',{}).get('event_id')
    if demand is None and source:
        demand=LearningDemand.objects.filter(user=conversation.user,source_event_id=source).first()
    if demand is None:
        initial=data.get('demand',{})
        demand,_=LearningDemand.objects.get_or_create(user=conversation.user,key=key,defaults={
            'conversation':conversation,'objective':facts['objective'],'registered_at':registered_at or timezone.now(),
            'initial_deadline':date.fromisoformat(facts['deadline']),'deadline':date.fromisoformat(facts['deadline']),
            'initial_urgency':initial.get('initial_urgency',''),'estimated_minutes':data.get('estimated_minutes'),
            'available_minutes':data.get('available_minutes')})
    if not demand.initial_urgency and data.get('demand',{}).get('initial_urgency'):
        demand.initial_urgency=data['demand']['initial_urgency']
    demand.deadline=date.fromisoformat(facts['deadline'])
    demand.estimated_minutes=data.get('estimated_minutes')
    demand.available_minutes=data.get('available_minutes')
    demand.save(update_fields=['deadline','estimated_minutes','available_minutes','initial_urgency','updated_at'])
    return demand


def record_event_demand(event):
    deadline=timezone.localdate(event.start)
    demand,_=LearningDemand.objects.get_or_create(user_id=event.user_id,key='event:'+str(event.pk),defaults={
        'source_event':event,'objective':event.title,'registered_at':event.created_at,'initial_deadline':deadline,'deadline':deadline,'status':'active'})
    demand.objective=event.title;demand.deadline=deadline
    if demand.status=='cancelled':demand.status='active'
    demand.save(update_fields=['objective','deadline','status','updated_at'])
    return demand


def record_plan_demand(plan):
    demand,_=LearningDemand.objects.get_or_create(user_id=plan.user_id,key='plan:'+str(plan.pk),defaults={
        'objective':plan.objective[:500] or plan.name,'registered_at':plan.created_at,'initial_deadline':plan.deadline,'deadline':plan.deadline,'status':'active'})
    return demand
