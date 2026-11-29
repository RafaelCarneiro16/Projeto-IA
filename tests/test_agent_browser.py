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
@override_settings(AGENT_PROVIDER='local', AGENT_EXTERNAL_CALLS_ENABLED=False)
class AgentBrowserTests(StaticLiveServerTestCase):
    def test_hybrid_cards_and_calendar_actions_in_real_browser(self):
        from datetime import timedelta
        from django.utils import timezone
        from apps.assistant.models import Conversation, Message, LLMCall
        from apps.assistant.calendar_actions import propose
        from apps.assistant.user_context import profile_notice
        user=get_user_model().objects.create_user('hybrid-browser','hybrid-browser@example.invalid')
        chat=Conversation.objects.create(user=user,title='Validação de propostas')
        start=timezone.now()+timedelta(days=3)
        operation={'action':'create','title':'<img src=x onerror="window.hybridUnsafe=true">','kind':'exercise','start':start.isoformat(),'end':(start+timedelta(hours=1)).isoformat()}
        first=propose(chat,[operation]); first['profile_notice']=profile_notice(user,chat)
        Message.objects.create(conversation=chat,role='assistant',text=first['text'],payload=first)
        second=propose(chat,[{**operation,'title':'Academia'}])
        Message.objects.create(conversation=chat,role='assistant',text=second['text'],payload=second)
        self.client.force_login(user)
        environment=os.environ.copy()
        environment.update(HYBRID_UI='1',AGENT_TEST_BASE=self.live_server_url,AGENT_TEST_SESSION=self.client.cookies['sessionid'].value,
            AGENT_TEST_CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=environment,capture_output=True,text=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(Event.objects.filter(user=user).count(),1)
        self.assertEqual(Event.objects.get(user=user).title,'Academia')
        self.assertFalse(LLMCall.objects.filter(interaction__message__conversation__user=user).exists())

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
            result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=environment,capture_output=True,text=True,timeout=120)
        finally:
            stop.set(); thread.join(timeout=10)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertTrue(Event.objects.filter(user=user,source='planner').exists())
        self.assertEqual(PlanProposal.objects.get(conversation__user=user).data['topics'][0]['difficulty'],4)
        from apps.assistant.models import LLMCall
        self.assertFalse(LLMCall.objects.filter(interaction__message__conversation__user=user).exists())
