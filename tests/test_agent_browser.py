"""Optional real browser integration. Uses only Django's temporary test database."""
import json
import os
from pathlib import Path
import subprocess
import unittest
import threading

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings

from apps.accounts.models import StudentProfile
from apps.calendar_app.models import Event
from apps.planner.models import AvailabilityWindow
from tests.test_agent import planning_facts
from tests.agent_fixtures import text_pdf
from apps.assistant.models import Interaction,PlanProposal
from apps.assistant.orchestrator import run_interaction


@unittest.skipUnless(os.environ.get('RUN_AGENT_BROWSER')=='1','Set RUN_AGENT_BROWSER=1 for headless Chrome validation.')
@override_settings(AGENT_PROVIDER='local')
class AgentBrowserTests(StaticLiveServerTestCase):
    def test_preview_and_confirm_in_real_browser(self):
        user=get_user_model().objects.create_user('browser-test','browser-test@example.com','test-password-123')
        user.is_staff=True; user.is_superuser=True; user.save()
        StudentProfile.objects.create(user=user)
        for day in range(7):
            AvailabilityWindow.objects.create(user=user,weekday=day,start_time='09:00',end_time='12:00')
        self.client.force_login(user)
        environment=os.environ.copy()
        environment.update(AGENT_TEST_BASE=self.live_server_url,AGENT_TEST_SESSION=self.client.cookies['sessionid'].value,
            AGENT_TEST_CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe',AGENT_TEST_FACTS=json.dumps(planning_facts()))
        document=Path('.cache/browser-synthetic.pdf')
        document.write_bytes(text_pdf(['MATERIAL SINTETICO: Calculo, limites e derivadas. Aprendizagem de funcoes e resolucao de exercicios.']))
        environment['AGENT_TEST_PDF']=str(document.resolve())
        stop=threading.Event()
        def worker():
            from django.db import close_old_connections
            try:
                while not stop.is_set():
                    interaction=Interaction.objects.filter(status='queued').first()
                    if interaction: run_interaction(interaction.pk)
                    stop.wait(.1)
            finally:
                close_old_connections()
        thread=threading.Thread(target=worker,daemon=True); thread.start()
        try:
            result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=environment,capture_output=True,text=True,timeout=90)
        finally:
            stop.set(); thread.join(timeout=10)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertTrue(Event.objects.filter(user=user,source='planner').exists())
        self.assertEqual(PlanProposal.objects.get(conversation__user=user).data['topics'][0]['difficulty'],4)
