import uuid
from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase,override_settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone
from apps.assistant.models import Conversation,Message,Interaction,AgentPolicy,InteractionEvidence
from apps.assistant.orchestrator import run_interaction,plan_response
from apps.assistant.calendar_actions import propose,resolve
from apps.assistant.conversation_flow import answer
from apps.assistant.diagnostics import record,diagnose
from apps.calendar_app.models import Event
from apps.study_plans.models import DailyGoal,StudyTask
from tests.test_hybrid_agent import decision,topic
from tests.test_agent import planning_facts


@override_settings(AGENT_PROVIDER='openai',AGENT_EXTERNAL_CALLS_ENABLED=True,AGENT_HYBRID_DIALOGUE_ENABLED=True,AGENT_CONTEXTUAL_CONFIRMATION_GATE=False)
class ContextualConversationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('context-test')
        self.chat=Conversation.objects.create(user=self.user)
        policy=AgentPolicy.current();policy.input_tokens=24000;policy.context_chars=20000;policy.save()
        self.client.force_login(self.user)

    def send(self,text,result):
        message=Message.objects.create(conversation=self.chat,role='user',text=text)
        interaction=Interaction.objects.create(message=message)
        with patch('apps.assistant.dialogue.complete',return_value=result):run_interaction(interaction.pk)
        self.chat.refresh_from_db();interaction.refresh_from_db()
        return self.chat.messages.filter(role='assistant').last().payload,interaction

    def test_short_answers_and_side_question_preserve_active_collection(self):
        card={'kind':'date','field':'deadline','prompt':'Qual a data?','options':[]}
        response,_=self.send('Planeje minha prova',decision(intents=['planning'],objective='Prova',questions=['Qual a data?'],interaction_card=card))
        old=self.chat.context['_flow']
        response,_=self.send('O que é recuperação ativa?',decision(transition='side_question',text='Tente lembrar sem consultar.'))
        self.assertIn('lembrar',response['text']);self.assertEqual(self.chat.context['_flow'],old)
        self.assertNotIn('profile_notice',response)
        history=self.client.get(reverse('assistant:history',args=[self.chat.pk])).json()
        self.assertEqual(history['context']['_flow']['card']['id'],old['card']['id'])

    def test_studying_topics_is_a_sufficient_goal_without_an_assessment_category(self):
        facts=planning_facts()
        response,_=self.send('Quero estudar limites até essa data.',decision(intents=['planning'],
            topics=[topic('Limites')],deadline=facts['deadline'],availability=facts['availability'],
            questions=['É prova, entrega ou revisão?']))
        self.assertEqual(response['kind'],'proposal');self.assertTrue(response['objective'].startswith('Estudar'))

    def test_history_does_not_stop_polling_with_a_reply_missing_from_the_snapshot(self):
        message=Message.objects.create(conversation=self.chat,role='user',text='Aguarde')
        run=Interaction.objects.create(message=message,status='processing')
        original=Interaction.objects.filter;completed=[]
        def finish_between_reads(*args,**kwargs):
            if not completed and kwargs.get('status__in')==['queued','processing']:
                Message.objects.create(conversation=self.chat,role='assistant',text='Resposta concluída',payload={'kind':'message'})
                original(pk=run.pk).update(status='succeeded');completed.append(True)
            return original(*args,**kwargs)
        with patch('apps.assistant.views.Interaction.objects.filter',side_effect=finish_between_reads):
            history=self.client.get(reverse('assistant:history',args=[self.chat.pk])).json()
        self.assertTrue(any(message['text']=='Resposta concluída' for message in history['messages']))

    def test_independent_task_remains_separate_from_the_study_objective(self):
        from apps.assistant.actions import confirm_proposal
        facts=planning_facts();self.chat.context={**facts,'_extra_operations':[{'action':'create_task','title':'Comprar material','objective':'Compras independentes','due_date':facts['deadline'],'plan_related':False}]};self.chat.save()
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Estudo e compras'))
        response=plan_response(run,self.chat);proposal,_=confirm_proposal(self.user,response['proposal_id'])
        self.assertNotEqual(StudyTask.objects.get(title='Comprar material').plan_id,proposal.study_plan.pk)

    def test_routine_and_calendar_intents_dispatch_focused_extraction_together(self):
        day=timezone.localdate();end=(day+timedelta(days=14)).isoformat()
        operation={'action':'create_series','title':'Trabalho','kind':'work','weekdays':[0,1,2,3,4],'start_date':day.isoformat(),'end_date':end,'start_time':'08:00','end_time':'12:00'}
        with patch('apps.assistant.dialogue.extract_routine',return_value={'operations':[operation],'questions':[]}) as extract:
            response,_=self.send('Organize minha rotina.',decision(intents=['routine','calendar'],questions=['Mais alguma coisa?']))
        self.assertEqual(response['kind'],'calendar_proposal');extract.assert_called_once()
        self.assertFalse(Event.objects.exists())

    def test_card_and_text_share_validation_and_old_card_is_rejected(self):
        response,_=self.send('Planejar',decision(intents=['planning'],objective='Prova',questions=['Qual data?'],interaction_card={'kind':'date','field':'deadline','prompt':'Qual data?','options':[]}))
        card=response['interaction_card'];reference={k:card[k] for k in ('id','version')}
        day=(timezone.localdate()+timedelta(days=8)).isoformat()
        self.assertEqual(answer(self.chat,reference,day)['deadline'],day)
        self.send('Mudei de objetivo',decision(transition='replace_objective',objective='Projeto',questions=['Qual entrega?']))
        self.assertNotIn('deadline',self.chat.context)
        with self.assertRaises(ValidationError):answer(self.chat,reference,day)

    def test_cancel_goal_invalidates_pending_without_deleting_saved_events(self):
        self.chat.context=planning_facts();self.chat.save()
        start=timezone.now()+timedelta(days=2)
        event=Event.objects.create(user=self.user,title='Independente',start=start,end=start+timedelta(hours=1))
        self.send('Deixa esse objetivo',decision(transition='cancel_objective',intents=['cancel']))
        self.assertEqual(self.chat.context['_flow']['stage'],'cancelled')
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())

    def test_daily_goal_creates_task_without_invented_event_and_confirmation_is_idempotent(self):
        day=(timezone.localdate()+timedelta(days=1)).isoformat()
        card=propose(self.chat,[{'action':'create_goal','title':'Resolver cinco questões','objective':'Praticar limites','due_date':day}])['calendar_proposal']
        self.assertFalse(StudyTask.objects.exists());self.assertFalse(DailyGoal.objects.exists())
        resolve(self.user,card['id'],card['version'],'confirm')
        resolve(self.user,card['id'],card['version'],'confirm')
        self.assertEqual(StudyTask.objects.count(),1);self.assertEqual(DailyGoal.objects.count(),1);self.assertFalse(Event.objects.exists())
        page=self.client.get(reverse('calendar_app:index')+'?date='+day)
        self.assertContains(page,'Resolver cinco questões');self.assertContains(page,'Metas deste dia')

    def test_composite_preview_and_save_are_atomic(self):
        from apps.assistant.actions import confirm_proposal
        self.chat.context={**planning_facts(),'_extra_operations':[{'action':'create_goal','title':'Resolver lista','objective':planning_facts()['objective'],'due_date':planning_facts()['deadline']}]};self.chat.save()
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Preparar prova e lista'))
        response=plan_response(run,self.chat)
        self.assertEqual(response['kind'],'proposal');self.assertFalse(StudyTask.objects.exists())
        plan,_=confirm_proposal(self.user,response['proposal_id'])
        self.assertTrue(plan.events.exists());self.assertTrue(DailyGoal.objects.exists())
        self.assertEqual(StudyTask.objects.filter(title='Resolver lista').count(),1)
        before=StudyTask.objects.count();confirm_proposal(self.user,plan.pk);self.assertEqual(before,StudyTask.objects.count())

    def test_mixed_preview_failure_rolls_back_tasks(self):
        day=(timezone.localdate()+timedelta(days=1)).isoformat()
        with self.assertRaises(ValidationError):propose(self.chat,[{'action':'create_goal','title':'Lista','objective':'Prova','due_date':day},{'action':'create','title':'Inválido'}])
        self.assertFalse(StudyTask.objects.exists());self.assertFalse(DailyGoal.objects.exists())

    def test_progress_confirmation_updates_the_same_goal_without_new_obligation(self):
        day=(timezone.localdate()+timedelta(days=1)).isoformat()
        prepared=propose(self.chat,[{'action':'create_goal','title':'Cinco questões','objective':'Praticar','due_date':day}])['calendar_proposal']
        resolve(self.user,prepared['id'],prepared['version'],'confirm')
        task=StudyTask.objects.get()
        progress=propose(self.chat,[{'action':'set_task_status','target_id':task.pk,'status':'done'}])['calendar_proposal']
        task.refresh_from_db();self.assertFalse(task.completed)
        resolve(self.user,progress['id'],progress['version'],'confirm')
        resolve(self.user,progress['id'],progress['version'],'confirm')
        task.refresh_from_db();self.assertTrue(task.completed)
        self.assertEqual(DailyGoal.objects.count(),1);self.assertFalse(Event.objects.exists())

    def test_repeated_text_confirmation_reports_saved_state(self):
        day=(timezone.localdate()+timedelta(days=1)).isoformat()
        prepared=propose(self.chat,[{'action':'create_goal','title':'Lista','objective':'Praticar','due_date':day}])['calendar_proposal']
        resolve(self.user,prepared['id'],prepared['version'],'confirm');self.chat.refresh_from_db()
        response,_=self.send('Confirmo essa prévia.',decision(intents=['confirm']))
        self.assertIn('já foi aplicada',response['text']);self.assertEqual(StudyTask.objects.count(),1)

    def test_focused_confirmation_accepts_current_and_routes_corrections_without_writes(self):
        from apps.assistant.calendar_actions import pending_reference
        day=(timezone.localdate()+timedelta(days=1)).isoformat()
        prepared=propose(self.chat,[{'action':'create_goal','title':'Lista','objective':'Praticar','due_date':day}])['calendar_proposal']
        message=Message.objects.create(conversation=self.chat,role='user',text='Pode adicionar tudo.',payload={'proposal_ref':pending_reference(self.chat)})
        run=Interaction.objects.create(message=message)
        with override_settings(AGENT_CONTEXTUAL_CONFIRMATION_GATE=True),patch('apps.assistant.dialogue.complete',return_value={'decision':'confirm','text':'Confirmar a proposta atual.'}) as model:
            run_interaction(run.pk)
        self.assertEqual(model.call_count,1);self.assertEqual(StudyTask.objects.count(),1)

    def test_new_paid_test_cap_is_cumulative_across_accounts(self):
        from decimal import Decimal
        from apps.assistant.models import LLMCall,ModelPrice,CreditPurchase
        from apps.assistant.limits import reserve,LimitReached
        self.user.username='hybrid-stage1-context-20261129-new';self.user.email='budget-new@example.invalid';self.user.save()
        other=get_user_model().objects.create_user('hybrid-stage1-context-20261129-old','budget-old@example.invalid')
        old=Interaction.objects.create(message=Message.objects.create(conversation=Conversation.objects.create(user=other),role='user',text='Teste anterior'))
        LLMCall.objects.create(interaction=old,provider='openai',component='understanding',model='gpt-6-luna',status='succeeded',reserved_tokens=100,reserved_usd=Decimal('.049'),cost_usd=Decimal('.049'),input_tokens=50,output_tokens=50)
        ModelPrice.objects.create(model='gpt-6-luna',version='context-test',input_per_million=1,cached_per_million=1,output_per_million=1)
        CreditPurchase.objects.create(amount_usd=5,reference='context-test-fixture')
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Novo teste'))
        with self.assertRaisesMessage(LimitReached,'US$ 0,05'):reserve(run,'understanding','gpt-6-luna','openai',2000,500)

    def test_exam_task_and_sessions_share_one_demand_after_composite_confirmation(self):
        from datetime import datetime,time,date
        from apps.assistant.models import LearningDemand
        from apps.assistant.actions import confirm_proposal
        facts=planning_facts();start=timezone.make_aware(datetime.combine(date.fromisoformat(facts['deadline']),time(15)))
        self.chat.context={**facts,'_extra_operations':[{'action':'create','title':'Prova','kind':'exam','start':start.isoformat(),'end':(start+timedelta(hours=1)).isoformat()},
            {'action':'create_goal','title':'Entregar lista','objective':'Resolver a lista como prática dos conteúdos','due_date':facts['deadline'],'plan_related':True}]};self.chat.save()
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Prova e lista'))
        response=plan_response(run,self.chat);self.assertFalse(Event.objects.exists())
        proposal,_=confirm_proposal(self.user,response['proposal_id'])
        self.assertEqual(Event.objects.filter(category='exam').count(),1)
        self.assertEqual(LearningDemand.objects.filter(user=self.user,status='active').count(),1)
        self.assertEqual(StudyTask.objects.get(title='Entregar lista').plan,proposal.study_plan)

    def test_editing_unscheduled_task_updates_its_goal_and_rejects_old_version(self):
        day=(timezone.localdate()+timedelta(days=2)).isoformat()
        initial=propose(self.chat,[{'action':'create_goal','title':'Lista','objective':'Prova','due_date':day}])['calendar_proposal']
        resolve(self.user,initial['id'],initial['version'],'confirm')
        task=StudyTask.objects.get()
        changed=propose(self.chat,[{'action':'update_task','target_id':task.pk,'title':'Cinco questões','due_date':timezone.localdate().isoformat()}])['calendar_proposal']
        task.refresh_from_db();self.assertEqual(task.title,'Lista')
        resolve(self.user,changed['id'],changed['version'],'confirm')
        task.refresh_from_db();self.assertEqual(task.title,'Cinco questões');self.assertEqual(task.daily_goal.date,timezone.localdate())
        stale=propose(self.chat,[{'action':'delete_task','target_id':task.pk}])['calendar_proposal']
        task.title='Corrigida manualmente';task.save()
        with self.assertRaises(ValidationError):resolve(self.user,stale['id'],stale['version'],'confirm')

    def test_card_http_retry_and_owner_isolation(self):
        import json
        response,_=self.send('Planejar',decision(intents=['planning'],questions=['Qual data?'],interaction_card={'kind':'date','field':'deadline','prompt':'Qual data?','options':[]}))
        card=response['interaction_card'];day=(timezone.localdate()+timedelta(days=4)).isoformat()
        data={'conversation_id':str(self.chat.pk),'request_key':str(uuid.uuid4()),'message':'Nesta data',
            'card_ref':json.dumps({k:card[k] for k in ('id','version')}),'card_value':json.dumps(day)}
        first=self.client.post(reverse('assistant:start_conversation'),data);self.assertEqual(first.status_code,202)
        second=self.client.post(reverse('assistant:start_conversation'),data);self.assertEqual(second.status_code,200)
        self.assertEqual(first.json()['interaction_id'],second.json()['interaction_id'])
        other=get_user_model().objects.create_user('isolated-card','isolated-card@example.invalid');self.client.force_login(other)
        self.assertEqual(self.client.post(reverse('assistant:start_conversation'),data).status_code,404)

    def test_diagnosis_requires_evidence_and_never_guesses_model_incapacity(self):
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Teste'))
        self.assertEqual(diagnose(run)['category'],5)
        record(run,'provider_input',{'authorization':'secret','message':'chave sk-abcdefghijklmnop'})
        self.assertNotIn('abcdefghijklmnop',str(run.evidence.stages));self.assertNotIn('secret',str(run.evidence.stages))
        record(run,'backend_error',{'exception_type':'IntegrityError'})
        report=diagnose(run);self.assertEqual(report['category'],4);self.assertFalse(report['model_limitation_established'])

    def test_material_scope_confirmation_does_not_write_and_text_can_confirm_scope(self):
        from apps.assistant.models import Document
        self.chat.context={**planning_facts(),'_topics_explicit':True};self.chat.save()
        Document.objects.create(conversation=self.chat,name='Lista parcial.pdf',file='synthetic.pdf',status='ready',size_bytes=1,sha256='a'*64)
        knowledge={'concepts':[],'documents':[{'text_complete':False}],'warnings':['Parte do material não foi analisada.']}
        with patch('apps.assistant.pedagogy.interpret_materials',return_value=knowledge):
            response,_=self.send('Prepare minha prova com a lista',decision(intents=['planning']))
            self.assertEqual(response['interaction_card']['field'],'topics');self.assertFalse(Event.objects.exists())
            self.assertFalse(StudyTask.objects.exists());self.assertIn('Parte do material',response['knowledge']['warnings'][0])
            response,_=self.send('Correto',decision(intents=['confirm']))
            self.assertEqual(response['kind'],'proposal');self.assertFalse(Event.objects.exists())

    def test_model_attribution_requires_review_of_actual_input_and_backend(self):
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Teste'))
        review={'category':3,'certainty':'baixa','expected_interpretation':'A','actual_interpretation':'B','basis':'Teste','corrections':[],'rechecks':[]}
        with self.assertRaises(ValueError):diagnose(run,review)
