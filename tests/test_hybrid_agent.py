"""Contract, isolation and transactional regressions. No external HTTP calls."""
import copy
import json
import uuid
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from apps.assistant.calendar_actions import propose, resolve, pending_card
from apps.assistant.models import CalendarProposal, Conversation, Message, Interaction, PlanProposal, AgentPolicy
from apps.assistant.orchestrator import run_interaction, plan_response
from apps.assistant.dialogue import SCHEMA, TOPIC
from apps.assistant.planning import validate_facts, build_schedule
from apps.assistant.user_context import snapshot
from apps.calendar_app.models import Event, RoutineCommitment, RoutineException
from apps.planner.models import AvailabilityWindow
from tests.test_agent import planning_facts


def decision(**changes):
    data = {key: None for key in SCHEMA['properties']}
    data.update(intents=['guidance'], text='Como posso ajudar com seus estudos?', memory='Informações ainda não fornecidas.', questions=[], operations=[])
    data.update(changes)
    return data


def topic(name, **changes):
    data = {k: None for k in TOPIC['properties']}
    data.update(name=name, content_type='procedural', prerequisites=[])
    data.update(changes)
    return data


@override_settings(AGENT_PROVIDER='openai', AGENT_EXTERNAL_CALLS_ENABLED=True, AGENT_HYBRID_DIALOGUE_ENABLED=True,AGENT_CONTEXTUAL_CONFIRMATION_GATE=False)
class HybridAgentTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('hybrid', 'hybrid@example.invalid')
        self.other = get_user_model().objects.create_user('other-hybrid', 'other-hybrid@example.invalid')
        self.chat = Conversation.objects.create(user=self.user)
        p = AgentPolicy.current(); p.input_tokens = 24000; p.context_chars = 20000; p.save()
        self.now = timezone.now()+timedelta(days=2)

    def send(self, text, data, payload=None):
        msg = Message.objects.create(conversation=self.chat, role='user', text=text, payload=payload or {})
        interaction = Interaction.objects.create(message=msg)
        with patch('apps.assistant.dialogue.complete', return_value=data) as complete:
            with patch('apps.assistant.dialogue.extract_routine',return_value={'operations':data['operations'],'questions':data['questions']}):
                run_interaction(interaction.pk)
        interaction.refresh_from_db(); self.chat.refresh_from_db()
        response = self.chat.messages.filter(role='assistant').last().payload
        return response, interaction, complete

    def event_op(self, **changes):
        result = {'action': 'create', 'title': 'Biblioteca', 'start': self.now.isoformat(), 'end': (self.now+timedelta(hours=1)).isoformat(), 'kind': 'personal'}
        result.update(changes)
        return result

    def test_semantic_missing_work_information_is_asked_once(self):
        data = decision(intents=['routine'], questions=['Quais dias da semana você trabalha e qual o intervalo de almoço?'], memory='Declarado: trabalho 7h–17h. Desconhecidos: dias e almoço.')
        response, interaction, complete = self.send('Trabalho das 7h às 17h.', data)
        self.assertIn('almoço', response['text']); self.assertEqual(interaction.status, 'succeeded')
        self.assertNotIn('profile_notice', response)
        self.assertEqual(complete.call_count, 1)
        response, _, complete = self.send('Segunda a sexta, almoço das 12h às 13h.', decision(memory='Declarado: trabalho seg–sex 7h–17h, almoço 12h–13h.'))
        self.assertNotIn('profile_notice', response)
        self.assertIn('almoço', complete.call_args.args[2]['user']['conversation']['_dialogue']['memory'])
        self.assertFalse(Event.objects.exists())

    def test_known_contents_are_not_asked_again_and_local_engine_plans(self):
        facts = planning_facts()
        response, _, _ = self.send('Planeje limites e derivadas.', decision(intents=['planning'], objective=facts['objective'], deadline=facts['deadline'], topics=[topic('Limites'), topic('Derivadas', prerequisites=['Limites'])], availability=facts['availability']))
        self.assertEqual(response['kind'], 'proposal')
        self.assertEqual(len(response['proposal']['topics']), 2)
        self.assertIn('effort_range', response['proposal']); self.assertIn('demand', response['proposal'])
        self.assertIn('Limites', response['proposal']['effort_range']['unknown_prior'])
        self.assertFalse(Event.objects.exists())

    def test_text_confirmation_uses_pending_proposal(self):
        prepared = propose(self.chat, [self.event_op()])['calendar_proposal']
        data = decision(intents=['confirm'], confirmation_id=prepared['id'], confirmation_version=prepared['version'])
        response, interaction, _ = self.send('Pode adicionar tudo.', data)
        self.assertEqual(interaction.status, 'succeeded'); self.assertIn('aplicadas', response['text'])
        self.assertEqual(Event.objects.count(), 1)

    def test_ambiguous_confirmation_never_writes(self):
        propose(self.chat, [self.event_op()])
        response, _, _ = self.send('Pode adicionar tudo.', decision(intents=['confirm']))
        self.assertEqual(response['kind'], 'questions'); self.assertFalse(Event.objects.exists())

    def test_visible_proposal_binding_does_not_depend_on_model_copying_uuid(self):
        from apps.assistant.calendar_actions import pending_reference
        propose(self.chat, [self.event_op()])
        reference = pending_reference(self.chat)
        response, _, _ = self.send('Pode confirmar.', decision(intents=['confirm']), {'proposal_ref':reference})
        self.assertIn('aplicadas', response['text'])
        self.assertEqual(Event.objects.count(), 1)

    def test_stale_visible_binding_rejects_newer_model_reference(self):
        from apps.assistant.calendar_actions import pending_reference
        propose(self.chat, [self.event_op()])
        old = pending_reference(self.chat)
        proposal = propose(self.chat, [self.event_op(title='Nova proposta')])['calendar_proposal']
        response, _, _ = self.send('Pode confirmar.', decision(intents=['confirm'], confirmation_id=proposal['id'], confirmation_version=proposal['version']), {'proposal_ref':old})
        self.assertEqual(response['kind'], 'questions')
        self.assertFalse(Event.objects.exists())

    def test_foreign_visible_binding_never_confirms_own_pending_proposal(self):
        propose(self.chat, [self.event_op()])
        reference = {'id':str(uuid.uuid4()), 'version':1, 'type':'calendar'}
        response, _, _ = self.send('Pode confirmar.', decision(intents=['confirm']), {'proposal_ref':reference})
        self.assertEqual(response['kind'], 'questions')
        self.assertFalse(Event.objects.exists())

    def test_simultaneous_correction_never_confirms(self):
        proposal = propose(self.chat, [self.event_op()])['calendar_proposal']
        response, _, _ = self.send('Pode adicionar, mas mude para sábado.', decision(intents=['confirm', 'calendar'], confirmation_id=proposal['id'], confirmation_version=proposal['version'], questions=['Qual horário no sábado?']))
        self.assertFalse(Event.objects.exists())
        self.assertEqual(response['kind'], 'questions')

    def test_new_availability_preserves_topics_and_invalidates_old_plan(self):
        self.chat.context = validate_facts(planning_facts()); self.chat.save()
        interaction = Interaction.objects.create(message=Message.objects.create(conversation=self.chat, role='user', text='Plano'))
        old = plan_response(interaction, self.chat)['proposal_id']
        windows = [{'weekday':5,'start':'09:00','end':'11:00'}]
        self.send('Só tenho sábado, das 9h às 11h.', decision(intents=['planning'], availability=windows))
        self.assertEqual(self.chat.context['availability'][0]['weekday'], 5)
        self.assertEqual(len(self.chat.context['topics']), len(planning_facts()['topics']))
        self.assertEqual(PlanProposal.objects.get(pk=old).status, 'replaced')

    def test_context_is_fresh_private_and_bounded(self):
        secret = Event.objects.create(user=self.other, title='Segredo', start=self.now, end=self.now+timedelta(hours=1))
        self.assertNotIn(secret.title, str(snapshot(self.user, self.chat)))
        window = AvailabilityWindow.objects.create(user=self.user, weekday=5, start_time='08:00', end_time='09:00')
        self.assertEqual(len(snapshot(self.user, self.chat)['availability']['value']), 1)
        window.delete()
        self.assertEqual(snapshot(self.user, self.chat)['availability']['value'], [])

    def test_long_chat_recovers_structured_memory(self):
        self.chat.context = {'_dialogue':{'memory':'Declarado: disponível somente sábado 9h–11h; trabalho seg–sex.'}}
        self.chat.save()
        for index in range(40): Message.objects.create(conversation=self.chat, role='user', text=f'Mensagem {index}')
        _, _, complete = self.send('Considere os mesmos horários.', decision())
        context = complete.call_args.args[2]
        self.assertEqual(len(context['recent']), 8)
        self.assertIn('sábado', context['user']['conversation']['_dialogue']['memory'])

    def test_malformed_semantic_data_is_not_persisted(self):
        response, interaction, _ = self.send('Planeje.', decision(topics=[{'name':'X'}]))
        self.assertEqual(interaction.status, 'failed'); self.assertEqual(response['kind'], 'error')
        self.assertFalse(Event.objects.exists())

    def test_provider_failure_releases_busy_state(self):
        from apps.assistant.providers import ProviderUnavailable
        msg = Message.objects.create(conversation=self.chat, role='user', text='Preciso de ajuda')
        run = Interaction.objects.create(message=msg)
        with patch('apps.assistant.dialogue.complete', side_effect=ProviderUnavailable('Indisponível')):
            run_interaction(run.pk)
        run.refresh_from_db(); self.assertEqual(run.status, 'unavailable'); self.assertIsNotNone(run.finished_at)

    def test_http_submission_queues_llm_without_waiting(self):
        self.client.force_login(self.user)
        with patch('apps.assistant.views.run_interaction') as run:
            response = self.client.post(reverse('assistant:start_conversation'), data=json.dumps({'message':'Explique limites de funções', 'request_key':str(uuid.uuid4())}), content_type='application/json')
        self.assertEqual(response.status_code, 202); run.assert_not_called()
        self.assertEqual(Interaction.objects.get().status, 'queued')

    def test_skip_profile_works_without_llm(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('assistant:start_conversation'), data=json.dumps({'message':'Continuar', 'action':'skip_profile', 'conversation_id':str(self.chat.pk), 'request_key':str(uuid.uuid4())}), content_type='application/json')
        self.assertEqual(response.status_code, 202)
        self.chat.refresh_from_db(); self.assertTrue(self.chat.context['_profile_skipped'])
        self.assertEqual(Interaction.objects.get().status, 'succeeded')

    def test_preview_rolls_back_calendar_changes_and_confirmation_is_idempotent(self):
        proposal = propose(self.chat, [self.event_op()])['calendar_proposal']
        self.assertFalse(Event.objects.exists())
        for _ in range(2): resolve(self.user, proposal['id'], proposal['version'], 'confirm')
        self.assertEqual(Event.objects.count(), 1)

    def test_confirmation_endpoint_checks_version_ownership_and_csrf(self):
        proposal = propose(self.chat, [self.event_op()])['calendar_proposal']
        url = reverse('assistant:calendar_proposal_action', args=[proposal['id'], 'confirm'])
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url, {'confirm':'yes','version':proposal['version']}).status_code, 404)
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(url, {'confirm':'yes','version':999}).status_code, 409)
        from django.test import Client
        client = Client(enforce_csrf_checks=True); client.force_login(self.user)
        self.assertEqual(client.post(url, {'confirm':'yes','version':proposal['version']}).status_code, 403)
        self.assertFalse(Event.objects.exists())

    def test_conflicting_batch_is_atomic(self):
        with self.assertRaises(ValidationError): propose(self.chat, [self.event_op(), self.event_op(title='Conflito')])
        self.assertFalse(Event.objects.exists()); self.assertFalse(CalendarProposal.objects.exists())

    def test_conflict_created_after_preview_prevents_confirmation(self):
        proposal = propose(self.chat, [self.event_op()])['calendar_proposal']
        Event.objects.create(user=self.user, title='Conflito', start=self.now, end=self.now+timedelta(hours=1))
        with self.assertRaises(ValidationError): resolve(self.user, proposal['id'], proposal['version'], 'confirm')
        self.assertEqual(Event.objects.count(), 1)
        self.assertEqual(CalendarProposal.objects.get().status, 'pending')

    def test_replaced_proposal_cannot_be_confirmed(self):
        old = propose(self.chat, [self.event_op()])['calendar_proposal']
        new = propose(self.chat, [self.event_op(title='Novo')])['calendar_proposal']
        self.assertEqual(new['version'], old['version']+1)
        with self.assertRaises(ValidationError): resolve(self.user, old['id'], old['version'], 'confirm')
        self.assertFalse(Event.objects.exists())

    def test_edited_target_invalidates_confirmation(self):
        event = Event.objects.create(user=self.user, title='Original', start=self.now, end=self.now+timedelta(hours=1))
        proposal = propose(self.chat, [{'action':'delete','target_id':event.pk}])['calendar_proposal']
        event.title='Alterado'; event.save()
        with self.assertRaises(ValidationError): resolve(self.user, proposal['id'], proposal['version'], 'confirm')
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())

    def test_other_account_target_is_rejected(self):
        event = Event.objects.create(user=self.other, title='Privado', start=self.now, end=self.now+timedelta(hours=1))
        with self.assertRaises(ValidationError): propose(self.chat, [{'action':'delete','target_id':event.pk}])

    def series_op(self):
        first = timezone.localdate()+timedelta(days=2)
        return dict(action='create_series',title='Trabalho',kind='work',weekdays=list(range(7)),start_date=first.isoformat(),end_date=(first+timedelta(days=4)).isoformat(),start_time='07:00',end_time='17:00')

    def test_series_and_exceptions_reuse_existing_domain(self):
        proposal = propose(self.chat, [self.series_op()])['calendar_proposal']
        self.assertFalse(RoutineCommitment.objects.exists())
        resolve(self.user, proposal['id'], proposal['version'], 'confirm')
        series = RoutineCommitment.objects.get(); self.assertEqual(series.occurrences.count(), 5)
        day = series.start_date.isoformat()
        proposal = propose(self.chat, [{'action':'except','target_id':series.pk,'start_date':day,'end_date':day}])['calendar_proposal']
        self.assertFalse(RoutineException.objects.exists())
        resolve(self.user, proposal['id'], proposal['version'], 'confirm')
        self.assertEqual(series.occurrences.count(), 4); self.assertEqual(RoutineException.objects.count(), 1)

    def test_unknown_recurrence_dates_are_not_invented(self):
        operation = self.series_op(); operation.pop('end_date')
        with self.assertRaises(ValidationError): propose(self.chat, [operation])
        self.assertFalse(RoutineCommitment.objects.exists())

    def test_one_time_exercise_uses_calendar_category(self):
        proposal = propose(self.chat, [self.event_op(kind='exercise')])['calendar_proposal']
        resolve(self.user, proposal['id'], proposal['version'], 'confirm')
        self.assertEqual(Event.objects.get().category, 'personal')

    def test_delete_single_occurrence_preserves_exception(self):
        p = propose(self.chat, [self.series_op()])['calendar_proposal']; resolve(self.user,p['id'],p['version'],'confirm')
        series = RoutineCommitment.objects.get(); event = series.occurrences.first()
        p = propose(self.chat, [{'action':'delete','target_id':event.pk}])['calendar_proposal']; resolve(self.user,p['id'],p['version'],'confirm')
        self.assertEqual(series.occurrences.count(),4); self.assertTrue(RoutineException.objects.filter(series=series,date=event.routine_date).exists())

    def test_cancelled_job_never_calls_provider(self):
        self.client.force_login(self.user)
        run = Interaction.objects.create(message=Message.objects.create(conversation=self.chat, role='user', text='Planeje'))
        response = self.client.post(reverse('assistant:cancel_interaction', args=[run.pk]))
        self.assertEqual(response.status_code,200)
        with patch('apps.assistant.dialogue.complete') as complete:
            run_interaction(run.pk)
        complete.assert_not_called(); self.assertEqual(self.chat.messages.filter(role='assistant').count(),1)

    def test_expired_worker_is_recovered_without_retrying(self):
        from apps.assistant.recovery import recover_stale
        expired = timezone.now()-timedelta(hours=1)
        run = Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Material'),status='processing',started_at=expired,heartbeat_at=expired)
        self.assertEqual(recover_stale(),1); self.assertEqual(recover_stale(),0)
        run.refresh_from_db(); self.assertEqual(run.status,'failed')
        self.assertEqual(self.chat.messages.filter(role='assistant').count(),1)

    def test_recent_heartbeat_preserves_active_job(self):
        from apps.assistant.recovery import recover_stale
        run = Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Material'),status='processing',started_at=timezone.now()-timedelta(hours=1),heartbeat_at=timezone.now())
        self.assertEqual(recover_stale(),0); run.refresh_from_db(); self.assertEqual(run.status,'processing')

    def test_point_move_preserves_other_sessions_and_tracks_completed_progress(self):
        from apps.assistant.actions import confirm_proposal
        from apps.assistant.planning import completed_progress
        self.chat.context=planning_facts(); self.chat.save()
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Plano'))
        response=plan_response(run,self.chat)
        plan,_=confirm_proposal(self.user,response['proposal_id'])
        event=plan.events.order_by('-start').first()
        originals={e.pk:(e.start,e.end) for e in plan.events.all() if e.pk!=event.pk}
        day=(timezone.localdate(event.start)+timedelta(days=2)).isoformat()
        proposed=propose(self.chat,[{'action':'move_study','target_id':event.pk,'start_date':day}])['calendar_proposal']
        self.assertIn('start',proposed['operations'][0])
        event.refresh_from_db(); self.assertNotEqual(timezone.localdate(event.start).isoformat(),day)
        resolve(self.user,proposed['id'],proposed['version'],'confirm')
        event.refresh_from_db(); self.assertEqual(timezone.localdate(event.start).isoformat(),day)
        self.assertEqual(originals,{e.pk:(e.start,e.end) for e in plan.events.all() if e.pk!=event.pk})
        event.status='done'; event.save(); plan.refresh_from_db()
        progress=completed_progress(plan)
        self.assertTrue(progress['review'] or progress['study'])
        self.assertIn(day,list(progress['last_review'].values())+list(progress['last_study'].values()))

    def test_semester_uses_existing_subjects_and_distributes_across_weeks(self):
        from apps.academics.models import Semester,Subject
        from apps.assistant.planning import profile_facts
        from apps.assistant.actions import confirm_proposal
        start=timezone.localdate()+timedelta(days=1)
        semester=Semester.objects.create(user=self.user,name='Semestre de teste',start_date=start,end_date=start+timedelta(days=27))
        Subject.objects.create(user=self.user,semester=semester,name='Cálculo')
        for day in range(7): AvailabilityWindow.objects.create(user=self.user,weekday=day,start_time='09:00',end_time='11:00')
        self.chat.context={'planning_mode':'semester','_semantic_dialogue':True}; self.chat.save()
        facts,_=profile_facts(self.user,self.chat)
        self.assertEqual(facts['topics'][0]['name'],'Cálculo')
        schedule=build_schedule(facts,[])
        self.assertGreater(len({s['week_start'] for s in schedule['sessions']}),2)
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Semestre'))
        response=plan_response(run,self.chat)
        proposal,_=confirm_proposal(self.user,response['proposal_id'])
        self.assertTrue(proposal.events.exists())

    def test_semester_replanning_subtracts_completed_week_without_erasing_future_weeks(self):
        facts={**planning_facts(),'planning_mode':'semester','deadline':(timezone.localdate()+timedelta(days=24)).isoformat()}
        schedule=build_schedule(facts,[])
        first=schedule['sessions'][0]
        progress={'weekly':{first['week_start']:{'study':{first['topic']:25},'review':{}}}}
        changed=build_schedule(facts,[],progress=progress)
        self.assertLess(changed['estimated_minutes'],schedule['estimated_minutes'])
        self.assertGreater(len({s['week_start'] for s in changed['sessions']}),2)

    def test_nightly_financial_cap_is_shared_across_experiment_accounts(self):
        from decimal import Decimal
        from apps.assistant.models import CreditPurchase,ModelPrice,LLMCall
        from apps.assistant.limits import reserve,LimitReached
        self.user.username='hybrid-stage1-cap-new'; self.user.save()
        self.other.username='hybrid-stage1-cap-old'; self.other.save()
        old=Interaction.objects.create(message=Message.objects.create(conversation=Conversation.objects.create(user=self.other),role='user',text='Anterior'))
        LLMCall.objects.create(interaction=old,component='understanding',provider='openai',model='gpt-6-luna',status='succeeded',reserved_tokens=100,reserved_usd=Decimal('.49'),cost_usd=Decimal('.49'),input_tokens=50,output_tokens=50)
        ModelPrice.objects.create(model='gpt-6-luna',version='test-cap',input_per_million=10,cached_per_million=10,output_per_million=10)
        CreditPurchase.objects.create(amount_usd=5,reference='test-cap')
        run=Interaction.objects.create(message=Message.objects.create(conversation=self.chat,role='user',text='Novo'))
        run._experiment_cost_cap=Decimal('.50')
        with self.assertRaisesMessage(LimitReached,'teto cumulativo'):
            reserve(run,'understanding','gpt-6-luna','openai',2000,500)

    def test_replanning_question_does_not_rebuild_the_entire_plan(self):
        self.chat.context=planning_facts(); self.chat.save()
        response,_,_=self.send('Troque a sessão.',decision(intents=['replan'],questions=['Qual sessão você deseja trocar?']))
        self.assertEqual(response['kind'],'questions'); self.assertFalse(PlanProposal.objects.exists())

    def test_declared_ten_hours_are_distributed_by_engine(self):
        facts = validate_facts({**planning_facts(), 'effort_minutes':600})
        result = build_schedule(facts, [])
        self.assertEqual(result['estimated_minutes'], 600)
        self.assertTrue(all(s['minutes'] <= 25 for s in result['sessions']))

    def test_initial_greeting_is_immediate_without_semantic_inference(self):
        response,interaction,complete=self.send('Olá!',decision())
        complete.assert_not_called()
        self.assertEqual(interaction.status,'succeeded');self.assertEqual(response['kind'],'message')

    def test_no_availability_creates_no_fake_study_windows(self):
        response, _, _ = self.send('Preciso estudar.', decision(intents=['planning'], objective='Prova', topics=[topic('Limites')], deadline=(timezone.localdate()+timedelta(days=10)).isoformat()))
        self.assertEqual(response['kind'], 'questions'); self.assertIn('availability', response['missing'])
        self.assertFalse(PlanProposal.objects.exists())

    def test_preventive_guidance_is_preserved_when_required_content_is_missing(self):
        response,_,_=self.send('Como me preparar para a próxima prova?',decision(intents=['guidance','planning'],
            text='Seus registros mostram início próximo do prazo. Podemos distribuir a preparação. Quais conteúdos serão cobrados nesta prova?',
            questions=['Quais conteúdos serão cobrados?']))
        self.assertIn('distribuir a preparação',response['text'])
        self.assertIn('Quais conteúdos',response['text'])
        self.assertEqual(response['text'].count('?'),1)
        self.assertFalse(PlanProposal.objects.exists())
