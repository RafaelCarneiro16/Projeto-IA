import os
from pathlib import Path
import subprocess
import unittest
from datetime import timedelta
from django.utils import timezone
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from apps.accounts.models import User, StudentProfile, BehavioralAnswer
from apps.calendar_app.models import Event, RoutineCommitment, RoutineDraft
from apps.assistant.models import LLMCall


@unittest.skipUnless(os.environ.get('RUN_AGENT_BROWSER')=='1', 'Set RUN_AGENT_BROWSER=1 for Chrome validation.')
@override_settings(AGENT_PROVIDER='local', AGENT_EXTERNAL_CALLS_ENABLED=False)
class ProfileBrowserTests(StaticLiveServerTestCase):
    def test_progressive_profile_and_routine(self):
        user=User.objects.create_user('profile-browser','browser-profile@example.com','test-password',first_name='Ana')
        StudentProfile.objects.create(user=user)
        self.client.force_login(user)
        env=os.environ.copy()
        env.update(PROFILE_UI='1',AGENT_TEST_BASE=self.live_server_url,AGENT_TEST_SESSION=self.client.cookies['sessionid'].value,
            PROFILE_ROUTINE_START=timezone.localdate().isoformat(),PROFILE_ROUTINE_END=(timezone.localdate()+timedelta(days=14)).isoformat(),
            AGENT_TEST_CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=env,capture_output=True,text=True,timeout=180)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(BehavioralAnswer.objects.get(user=user,question_key='B01').value,4)
        self.assertEqual(RoutineCommitment.objects.filter(user=user).count(),2)
        self.assertTrue(Event.objects.filter(user=user,routine_series__isnull=False).exists())
        self.assertFalse(RoutineDraft.objects.filter(user=user,status='draft').exists())
        self.assertFalse(LLMCall.objects.exists())
