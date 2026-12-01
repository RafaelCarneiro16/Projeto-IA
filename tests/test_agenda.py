import json
import uuid
from datetime import datetime,time,timedelta
from django.test import TestCase,Client
from django.urls import reverse
from django.utils import timezone
from django.core.exceptions import ValidationError
from apps.accounts.models import User,StudentProfile
from apps.calendar_app.models import Event,ActivityChecklist,ExecutionRecord,ReplanningRequest
from apps.calendar_app.execution import set_status,move_event,task_status,available_intervals
from apps.study_plans.models import StudyPlan,StudyTask
from apps.planner.models import AvailabilityWindow

class AgendaTests(TestCase):
 def setUp(self):
  self.user=User.objects.create_user('agenda','agenda@example.com','test-password');self.other=User.objects.create_user('other-agenda','other-agenda@example.com','test-password')
  self.client.force_login(self.user);self.day=timezone.localdate()+timedelta(days=1)
  self.start=timezone.make_aware(datetime.combine(self.day,time(9)))
  self.plan=StudyPlan.objects.create(user=self.user,name='Minha prova',objective='Aprender limites',start_date=self.day,deadline=self.day+timedelta(days=7))
  self.task=StudyTask.objects.create(user=self.user,plan=self.plan,title='Exercícios de limites',due_date=self.day)
 def event(self,**changes):
  data=dict(user=self.user,title='Estudar limites',category='study',start=self.start,end=self.start+timedelta(hours=1),flexible=True)
  data.update(changes);return Event.objects.create(**data)
 def test_all_five_views_and_detail_and_plans_render(self):
  e=self.event(study_task=self.task)
  for view in ('day','week','month','commitments','routine'):
   response=self.client.get('/agenda/',{'view':view,'date':self.day.isoformat()});self.assertEqual(response.status_code,200)
  self.assertEqual(self.client.get(reverse('calendar_app:detail',args=[e.pk])).status_code,200)
  self.assertEqual(self.client.get(reverse('study_plans:detail',args=[self.plan.pk])).status_code,200)
 def test_month_defaults_to_all_calendar_activities(self):
  response=self.client.get('/agenda/',{'view':'month','date':self.day.isoformat()})
  self.assertEqual(response.context['calendar_scope'],'all')
  self.assertContains(response,'value="all" selected')
  filtered=self.client.get('/agenda/',{'view':'month','scope':'relevant','date':self.day.isoformat()})
  self.assertEqual(filtered.context['calendar_scope'],'relevant')
 def test_completion_syncs_bidirectionally_without_assuming_minutes(self):
  e=self.event(study_task=self.task);set_status(self.user,e.pk,'done');self.task.refresh_from_db();self.assertTrue(self.task.completed)
  self.assertEqual(self.plan.progress,100);e.refresh_from_db();self.assertIsNone(e.actual_minutes)
  task_status(self.user,self.task,'planned');e.refresh_from_db();self.assertEqual(e.status,'planned')
  self.assertEqual(ExecutionRecord.objects.count(),2)
 def test_deleting_plan_activity_removes_calendar_block_and_updates_day_total(self):
  linked=self.event(study_task=self.task)
  independent=self.event(category='personal')

  response=self.client.post(reverse('study_plans:task_delete',args=[self.task.pk]))

  self.assertEqual(response.status_code,302)
  self.assertFalse(Event.objects.filter(pk=linked.pk).exists())
  day=self.client.get('/agenda/',{'date':self.day.isoformat()})
  self.assertEqual(day.context['plan_total'],0)
  self.assertEqual([event.pk for event in day.context['activities']],[independent.pk])

 def test_deleting_calendar_block_removes_linked_plan_activity(self):
  linked=self.event(study_task=self.task)

  response=self.client.post(reverse('calendar_app:event_delete',args=[linked.pk]))

  self.assertEqual(response.status_code,302)
  self.assertFalse(Event.objects.filter(pk=linked.pk).exists())
  self.assertFalse(self.plan.tasks.exists())
 def test_partial_minutes_and_difficulties_are_user_reports(self):
  e=self.event(study_task=self.task);set_status(self.user,e.pk,'partial',20,'Dúvida na fatoração','developing')
  self.task.refresh_from_db();self.assertFalse(self.task.completed);self.assertEqual(self.task.execution_state,'partial')
  e.refresh_from_db();self.assertEqual(e.actual_minutes,20);self.assertEqual(e.difficulty_note,'Dúvida na fatoração')
  r=self.client.get('/agenda/',{'date':self.day.isoformat()});self.assertEqual(r.context['stats']['actual'],20)
 def test_checklist_idempotent_and_owned(self):
  e=self.event();item=ActivityChecklist.objects.create(user=self.user,event=e,title='Revisar forma padrão')
  url=reverse('calendar_app:checklist',args=[item.pk]);self.client.post(url,{'completed':'yes'});self.client.post(url,{'completed':'yes'})
  self.assertEqual(ExecutionRecord.objects.filter(action='checklist').count(),1)
  self.client.force_login(self.other);self.assertEqual(self.client.post(url,{'completed':'no'}).status_code,404)
 def test_move_confirm_version_conflicts_and_plan_dates(self):
  e=self.event(study_task=self.task);url=reverse('calendar_app:move',args=[e.pk]);version=e.updated_at.isoformat()
  data={'start':(self.start+timedelta(hours=2)).isoformat(),'end':(self.start+timedelta(hours=3)).isoformat(),'version':version,'confirmed':False}
  self.assertEqual(self.client.post(url,json.dumps(data),content_type='application/json').status_code,409)
  data['confirmed']=True;self.assertEqual(self.client.post(url,json.dumps(data),content_type='application/json').status_code,200)
  self.assertEqual(self.client.post(url,json.dumps(data),content_type='application/json').status_code,409)
  e.refresh_from_db();self.assertEqual(e.status,'deferred')
  with self.assertRaises(ValidationError):move_event(self.user,e.pk,self.start+timedelta(days=30),self.start+timedelta(days=30,hours=1))
 def test_fixed_and_planner_cannot_be_dragged_or_marked_as_tasks(self):
  fixed=self.event(category='personal',flexible=False)
  with self.assertRaises(ValidationError):set_status(self.user,fixed.pk,'done')
  with self.assertRaises(ValidationError):move_event(self.user,fixed.pk,self.start,self.start+timedelta(hours=2))
  planner=self.event(source='planner')
  with self.assertRaises(ValidationError):move_event(self.user,planner.pk,self.start,self.start+timedelta(hours=2))
 def test_conflict_move_does_not_modify_existing_events(self):
  e=self.event();busy=self.event(title='Aula',category='class',start=self.start+timedelta(hours=2),end=self.start+timedelta(hours=3))
  with self.assertRaises(ValidationError):move_event(self.user,e.pk,busy.start,busy.end)
  e.refresh_from_db();self.assertEqual(e.start,self.start)
 def test_create_linked_task_and_checklist_then_edit_no_duplicates(self):
  data={'title':'Limites','category':'study','start':self.start.strftime('%Y-%m-%dT%H:%M'),'end':(self.start+timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'),'study_task':self.task.pk,'priority':'1','flexible':'on','checklist_text':'Revisar definições\nResolver exercícios'}
  r=self.client.post(reverse('calendar_app:event_create'),data);self.assertEqual(r.status_code,302,r.context['form'].errors if r.context else '')
  e=Event.objects.get();self.assertEqual(e.checklist.count(),2)
  data['expected_version']=e.updated_at.isoformat();r=self.client.post(reverse('calendar_app:event_edit',args=[e.pk]),data);self.assertEqual(r.status_code,302)
  self.assertEqual(Event.objects.count(),1);self.assertEqual(e.checklist.count(),2)
  r=self.client.post(reverse('calendar_app:event_create'),data);self.assertEqual(r.status_code,200);self.assertEqual(Event.objects.count(),1)
 def test_cross_user_relation_and_routes_are_denied(self):
  e=self.event();self.client.force_login(self.other)
  for route in ('detail','event_edit','replan'):self.assertEqual(self.client.get(reverse('calendar_app:'+route,args=[e.pk])).status_code,404)
  self.assertEqual(self.client.post(reverse('calendar_app:status',args=[e.pk]),{'status':'done'}).status_code,404)
  self.assertEqual(self.client.get(reverse('study_plans:detail',args=[self.plan.pk])).status_code,404)
 def test_availability_is_declared_and_subtracts_commitments(self):
  self.assertEqual(available_intervals(self.user,self.day),[])
  AvailabilityWindow.objects.create(user=self.user,weekday=self.day.weekday(),start_time=time(8),end_time=time(12))
  self.event();free=available_intervals(self.user,self.day);self.assertEqual(len(free),2)
  self.assertEqual(sum(int((r-l).total_seconds()/60) for l,r in free),180)
 def test_replanning_is_recorded_without_calendar_changes(self):
  e=self.event(study_task=self.task)
  self.client.post(reverse('calendar_app:replan',args=[e.pk]),{'reason':'Preciso de mais tempo'})
  self.assertEqual(ReplanningRequest.objects.get().plan,self.plan);e.refresh_from_db();self.assertEqual(e.start,self.start)
 def test_api_scoped_and_month_compact(self):
  self.event();self.event(user=self.other,title='PRIVADO')
  r=self.client.get(reverse('calendar_app:events'),{'start':self.start.isoformat(),'end':(self.start+timedelta(days=1)).isoformat()})
  self.assertEqual(len(r.json()),1);self.assertNotIn('PRIVADO',r.content.decode())
 def test_csrf_required_for_new_writes(self):
  e=self.event();c=Client(enforce_csrf_checks=True);c.force_login(self.user)
  for route in ('status','move','replan'):self.assertEqual(c.post(reverse('calendar_app:'+route,args=[e.pk]),{}).status_code,403)

 def test_creation_request_key_prevents_repeated_form_submission(self):
  data={'title':'Compromisso único','category':'personal','start':self.start.strftime('%Y-%m-%dT%H:%M'),'end':(self.start+timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'),'request_key':str(uuid.uuid4())}
  for _ in range(2):self.assertEqual(self.client.post(reverse('calendar_app:event_create'),data).status_code,302)
  self.assertEqual(Event.objects.count(),1);self.assertEqual(ExecutionRecord.objects.filter(action='create').count(),1)

 def test_unknown_actual_time_can_be_restored_and_deadline_does_not_move(self):
  e=self.event(study_task=self.task);set_status(self.user,e.pk,'partial',25);set_status(self.user,e.pk,'done',None)
  e.refresh_from_db();self.assertIsNone(e.actual_minutes)
  self.task.refresh_from_db();self.assertEqual(self.task.due_date,self.day)

 def test_replanning_deduplication_and_explicit_review(self):
  e=self.event(study_task=self.task);url=reverse('calendar_app:replan',args=[e.pk])
  for _ in range(2):self.client.post(url,{'reason':'Preciso de mais tempo'})
  self.assertEqual(ReplanningRequest.objects.count(),1);item=ReplanningRequest.objects.get()
  self.client.post(reverse('calendar_app:resolve_replan',args=[item.pk]));item.refresh_from_db();self.assertEqual(item.status,'resolved')
  e.refresh_from_db();self.assertEqual(e.start,self.start)
  self.client.force_login(self.other);self.assertEqual(self.client.post(reverse('calendar_app:resolve_replan',args=[item.pk])).status_code,404)

 def test_confirmed_plan_bridge_preserves_events_and_is_idempotent(self):
  from apps.assistant.models import PlanProposal,Conversation
  from apps.study_plans.integration import attach_confirmed_proposal
  proposal=PlanProposal.objects.create(conversation=Conversation.objects.create(user=self.user),objective='Estudar cálculo',status='confirmed',data={})
  event=self.event(source='planner');proposal.events.add(event)
  linked=attach_confirmed_proposal(proposal);again=attach_confirmed_proposal(proposal)
  self.assertEqual(linked.pk,again.pk);self.assertEqual(Event.objects.count(),1);self.assertEqual(linked.tasks.count(),1)

 def test_plan_edit_invalidates_stale_calendar_version(self):
  event=self.event(study_task=self.task);version=event.updated_at.isoformat()
  self.task.title='Título revisado pelo plano';self.task.save()
  event.refresh_from_db();self.assertEqual(event.title,self.task.title);self.assertNotEqual(event.updated_at.isoformat(),version)
  with self.assertRaises(ValidationError):set_status(self.user,event.pk,'done',version=version)
