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
