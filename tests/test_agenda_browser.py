import json,os,subprocess,unittest
from datetime import datetime,time,timedelta
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from django.utils import timezone
from apps.accounts.models import User,StudentProfile
from apps.calendar_app.models import Event,ActivityChecklist
from apps.study_plans.models import StudyPlan,StudyTask
from apps.assistant.models import LLMCall

@unittest.skipUnless(os.environ.get('RUN_AGENT_BROWSER')=='1','Set RUN_AGENT_BROWSER=1 for Chrome validation.')
@override_settings(AGENT_PROVIDER='local',AGENT_EXTERNAL_CALLS_ENABLED=False)
class AgendaBrowserTests(StaticLiveServerTestCase):
 def test_real_browser_zoom(self):
  from apps.calendar_app.models import RoutineCommitment
  from apps.calendar_app.routine_services import save_series
  from apps.study_plans.models import DailyGoal
  user=User.objects.create_user('agenda-zoom','agenda-zoom@example.invalid','test-password')
  StudentProfile.objects.create(user=user);self.client.force_login(user)
  today=timezone.localdate()
  for begin,end in [(time(7),time(11)),(time(12,30),time(17,30))]:
   save_series(RoutineCommitment(user=user,title='Expediente',kind='work',weekdays=list(range(7)),start_time=begin,end_time=end,start_date=today,end_date=today+timedelta(days=7)))
  plan=StudyPlan.objects.create(user=user,name='Próximo objetivo',objective='Praticar',deadline=today+timedelta(days=10))
  task=StudyTask.objects.create(user=user,plan=plan,title='Prática sem horário',due_date=today)
  DailyGoal.objects.create(user=user,task=task,date=today)
  start=timezone.make_aware(datetime.combine(today,time(19)))
  Event.objects.create(user=user,title='Revisar limites',category='study',start=start,end=start+timedelta(hours=1))
  env=os.environ.copy();env.update(AGENT_TEST_BASE=self.live_server_url,AGENT_TEST_SESSION=self.client.cookies['sessionid'].value,AGENT_TEST_CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
  for zoom in (.75,.9,1,1.1,1.25,1.5):
   with self.subTest(zoom=zoom):
    env['AGENDA_BROWSER_ZOOM']=str(zoom)
    result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=env,capture_output=True,text=True,timeout=100)
    self.assertEqual(result.returncode,0,result.stdout+result.stderr)

 def test_execution_and_calendar_in_chrome(self):
  user=User.objects.create_user('agenda-browser','agenda-browser@example.com','test-password',first_name='Ana');StudentProfile.objects.create(user=user)
  today=timezone.localdate();start=timezone.make_aware(datetime.combine(today,time(9)))
  plan=StudyPlan.objects.create(user=user,name='Preparação para Cálculo',objective='Compreender limites e resolver aplicações',start_date=today,deadline=today+timedelta(days=7))
  first=StudyTask.objects.create(user=user,plan=plan,title='Limites',due_date=today)
  second=StudyTask.objects.create(user=user,plan=plan,title='Aplicações',due_date=today+timedelta(days=2))
  event=Event.objects.create(user=user,title='Estudar limites',start=start,end=start+timedelta(hours=1),category='study',study_task=first,flexible=True)
  ActivityChecklist.objects.create(user=user,event=event,title='Revisar forma padrão')
  Event.objects.create(user=user,title='Aula de Cálculo',start=start+timedelta(hours=2),end=start+timedelta(hours=3),category='class')
  Event.objects.create(user=user,title='Prova de Cálculo',start=start+timedelta(days=4,hours=1),end=start+timedelta(days=4,hours=3),category='exam')
  self.client.force_login(user);env=os.environ.copy()
  env.update(AGENDA_UI='1',AGENT_TEST_BASE=self.live_server_url,AGENT_TEST_SESSION=self.client.cookies['sessionid'].value,AGENT_TEST_CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe',AGENDA_FIXTURE=json.dumps({'event':event.pk,'plan':plan.pk,'task':second.pk,'start':(start+timedelta(hours=5)).strftime('%Y-%m-%dT%H:%M'),'end':(start+timedelta(hours=6)).strftime('%Y-%m-%dT%H:%M')}))
  result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=env,capture_output=True,text=True,timeout=180)
  self.assertEqual(result.returncode,0,result.stdout+result.stderr)
  event.refresh_from_db();self.assertEqual(event.status,'partial');self.assertEqual(event.actual_minutes,25)
  self.assertTrue(event.checklist.get().completed);self.assertEqual(Event.objects.filter(study_task=second).count(),1)
  self.assertFalse(LLMCall.objects.exists())

 def test_redesign_integrations_in_chrome(self):
  from apps.study_plans.models import DailyGoal
  from apps.academics.models import Semester,Subject
  user=User.objects.create_user('agenda-redesign-browser','agenda-redesign-browser@example.invalid','test-password')
  StudentProfile.objects.create(user=user)
  day=timezone.localdate()+timedelta(days=1);start=timezone.make_aware(datetime.combine(day,time(18)))
  semester=Semester.objects.create(user=user,name='Semestre de teste',start_date=day,end_date=day+timedelta(days=60))
  subject=Subject.objects.create(user=user,semester=semester,name='Cálculo')
  from apps.calendar_app.models import RoutineCommitment
  from apps.calendar_app.routine_services import save_series
  save_series(RoutineCommitment(user=user,title='Sono noturno',kind='sleep',weekdays=list(range(7)),start_time=time(23),end_time=time(6),start_date=day,end_date=day+timedelta(days=5)))
  plan=StudyPlan.objects.create(user=user,name='Objetivo da agenda',objective='Praticar limites',start_date=day,deadline=day+timedelta(days=14))
  task=StudyTask.objects.create(user=user,plan=plan,title='Estudo vinculado',due_date=day+timedelta(days=3))
  event=Event.objects.create(user=user,title='Estudo vinculado',category='study',start=start,end=start+timedelta(hours=1),study_task=task,flexible=True)
  DailyGoal.objects.create(user=user,task=task,date=day)
  goal_task=StudyTask.objects.create(user=user,plan=plan,title='Meta sem sessão',due_date=day)
  DailyGoal.objects.create(user=user,task=goal_task,date=day)
  Event.objects.bulk_create([Event(user=user,title=f'Cadastro paginado {i:02}',category='personal',start=start+timedelta(days=7+i),end=start+timedelta(days=7+i,hours=1)) for i in range(28)])
  other=User.objects.create_user('agenda-private','agenda-private@example.invalid')
  private=Event.objects.create(user=other,title='COMPROMISSO PRIVADO',start=start,end=start+timedelta(hours=1),category='study')
  self.client.force_login(user);env=os.environ.copy()
  env.update(AGENDA_REDESIGN_UI='1',AGENT_TEST_BASE=self.live_server_url,AGENT_TEST_SESSION=self.client.cookies['sessionid'].value,AGENT_TEST_CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe',AGENDA_FIXTURE=json.dumps({'event':event.pk,'plan':plan.pk,'task':task.pk,'subject':subject.pk,'private':private.pk,'night':True,'day':day.isoformat(),'endDate':(day+timedelta(days=5)).isoformat()}))
  result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=env,capture_output=True,text=True,timeout=240)
  self.assertEqual(result.returncode,0,result.stdout+result.stderr)
  task.refresh_from_db();event.refresh_from_db()
  self.assertEqual(task.daily_goal.date,timezone.localdate(event.start))
  private.refresh_from_db();self.assertEqual(private.status,'planned')
  self.assertFalse(LLMCall.objects.exists())
