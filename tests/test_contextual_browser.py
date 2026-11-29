import os,json,threading,subprocess,unittest,uuid
from datetime import timedelta
from unittest.mock import patch
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from django.utils import timezone
from django.db import close_old_connections
from apps.accounts.models import User
from apps.assistant.models import Conversation,Message,Interaction,LLMCall,AgentPolicy
from apps.assistant.orchestrator import run_interaction
from tests.test_hybrid_agent import decision


@unittest.skipUnless(os.environ.get('RUN_AGENT_BROWSER')=='1','Optional Chrome journey.')
@override_settings(AGENT_PROVIDER='openai',AGENT_EXTERNAL_CALLS_ENABLED=True)
class ContextualBrowserTests(StaticLiveServerTestCase):
    def test_all_cards_submit_persist_and_reload(self):
        user=User.objects.create_user('context-browser');self.client.force_login(user)
        policy=AgentPolicy.current();policy.messages_per_minute=30;policy.input_tokens=24000;policy.context_chars=20000;policy.save()
        ids={}
        for kind,field in [('single','answer'),('multiple','topics'),('date','deadline'),('availability','availability'),('mastery','mastery'),('text','objective')]:
            card={'id':str(uuid.uuid4()),'version':1,'kind':kind,'field':field,'prompt':'Próximo passo: '+kind,'options':['Limites','Derivadas']}
            chat=Conversation.objects.create(user=user,title=kind,context={'topics':[{'name':'Limites'}],'_flow':{'stage':'collecting','version':1,'card':card}})
            Message.objects.create(conversation=chat,role='assistant',text=card['prompt'],payload={'kind':'questions','interaction_card':card})
            ids[kind]=str(chat.pk)
        stop=threading.Event()
        from apps.assistant.calendar_actions import propose
        goal_chat=Conversation.objects.create(user=user,title='Meta diária')
        proposal=propose(goal_chat,[{'action':'create_goal','title':'Resolver cinco questões','objective':'Praticar','due_date':(timezone.localdate()+timedelta(days=5)).isoformat()}])
        Message.objects.create(conversation=goal_chat,role='assistant',text=proposal['text'],payload=proposal)
        def worker():
            try:
                while not stop.is_set():
                    run=Interaction.objects.filter(status='queued').first()
                    if run:
                        with patch('apps.assistant.dialogue.complete',return_value=decision(text='Resposta validada.')):run_interaction(run.pk)
                    stop.wait(.1)
            finally:close_old_connections()
        thread=threading.Thread(target=worker,daemon=True);thread.start()
        env=os.environ.copy();env.update(CONTEXT_UI='1',CONTEXT_FIXTURES=json.dumps(ids),CONTEXT_DATE=(timezone.localdate()+timedelta(days=5)).isoformat(),AGENT_TEST_BASE=self.live_server_url,AGENT_TEST_SESSION=self.client.cookies['sessionid'].value,AGENT_TEST_CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        try:result=subprocess.run(['node','scripts/agent-browser-smoke.mjs'],env=env,capture_output=True,text=True,timeout=200)
        finally:stop.set();thread.join(10)
        states=list(Interaction.objects.filter(message__conversation__user=user).values('status','reason','intent','message__conversation__title'))
        self.assertEqual(result.returncode,0,result.stdout+result.stderr+json.dumps(states))
        for kind,pk in ids.items():
            chat=Conversation.objects.get(pk=pk)
            self.assertEqual(chat.messages.filter(role='user').count(),1)
            self.assertNotIn('card',chat.context['_flow'])
        self.assertFalse(LLMCall.objects.exists())
        from apps.study_plans.models import DailyGoal
        from apps.calendar_app.models import Event
        self.assertEqual(DailyGoal.objects.filter(user=user).count(),1)
        self.assertFalse(Event.objects.filter(user=user).exists())
