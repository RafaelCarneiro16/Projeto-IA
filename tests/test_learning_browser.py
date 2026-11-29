import os,subprocess,unittest
from datetime import timedelta
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from apps.accounts.models import User,StudentProfile
from apps.accounts.questionnaires import SETS,options
from apps.accounts.questionnaire_views import save_answer
from apps.assistant.models import Conversation,LLMCall
from apps.calendar_app.models import Event,ClassReflection,ReviewRecommendation,ReviewAttempt
from apps.planner.models import AvailabilityWindow
from apps.study_plans.models import StudyPlan


@unittest.skipUnless(os.environ.get('RUN_AGENT_BROWSER')=='1','Set RUN_AGENT_BROWSER=1 for Chrome validation.')
@override_settings(AGENT_PROVIDER='local',AGENT_EXTERNAL_CALLS_ENABLED=False)
class LearningBrowserTests(StaticLiveServerTestCase):
    def test_learning_and_responsive_agenda(self):
        user=User.objects.create_user('learning-browser','learning-browser@example.invalid')
        StudentProfile.objects.create(user=user)
        now=timezone.now()
        lesson=Event.objects.create(user=user,title='Aula sintética',category='class',start=now-timedelta(hours=3),end=now-timedelta(hours=1))
        StudyPlan.objects.create(user=user,name='Objetivo sintético',objective='Estudar cálculo',deadline=timezone.localdate()+timedelta(days=20))
        for day in range(7):AvailabilityWindow.objects.create(user=user,weekday=day,start_time='09:00',end_time='11:00')
        for question in SETS['learning']:
            value=options(question)[0][0]
            save_answer(user,'learning',question['id'],[value] if question.get('tipo')=='multipla' else value)
        self.client.force_login(user)
        env=os.environ.copy();env.update(LEARNING_UI='1',LEARNING_CLASS_PATH=reverse('calendar_app:detail',args=[lesson.pk]),
            AGENT_TEST_BASE=self.live_server_url,AGENT_TEST_SESSION=self.client.cookies['sessionid'].value,
            AGENT_TEST_CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=env,capture_output=True,text=True,timeout=300)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(ClassReflection.objects.get(user=user).comprehension,1)
        self.assertEqual(ReviewAttempt.objects.get(user=user).correct,4)
        self.assertEqual(ReviewRecommendation.objects.filter(user=user,status='pending').count(),1)
        self.assertEqual(Event.objects.get(user=user,category='study').actual_minutes,20)
        self.assertTrue(Conversation.objects.filter(user=user,context___entry='routine').exists())
        self.assertEqual(AvailabilityWindow.objects.get(user=user,weekday=0).end_time.hour,12)
        self.assertFalse(LLMCall.objects.exists())
