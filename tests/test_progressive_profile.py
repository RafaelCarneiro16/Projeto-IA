from datetime import date, datetime, timedelta, time
import json
from unittest.mock import patch
from django.test import TestCase, Client, override_settings
from django.utils import timezone
from django.urls import reverse
from django.core.exceptions import ValidationError
from apps.accounts.models import User, StudentProfile, BehavioralAnswer, ProfileObservation
from apps.accounts.profile_data import profile_progress, personalization_context
from apps.accounts.questionnaires import BEHAVIOR,LEARNING
ALL_QUESTIONS=tuple({q['id']:q for q in (*BEHAVIOR,*LEARNING)}.values())
from apps.planner.models import StudyStyleAnswer, AvailabilityWindow
from apps.calendar_app.models import Event, RoutineCommitment, RoutineDraft, RoutineException
from apps.calendar_app.routine_services import save_series, confirm_draft, remove_series
from apps.calendar_app.routine_interpreter import local_interpret
from apps.assistant.models import LLMCall, Interaction


@override_settings(AGENT_PROVIDER='local', AGENT_EXTERNAL_CALLS_ENABLED=False)
class ProgressiveProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('profile-student', 'profile@example.com', 'test-strong-password', first_name='Ana')
        self.other = User.objects.create_user('other-student', 'other@example.com', 'test-strong-password')
        self.profile = StudentProfile.objects.create(user=self.user)
        self.client.force_login(self.user)

    def series(self, **changes):
        data = dict(user=self.user, title='Trabalho', kind='work', weekdays=[0, 1, 2, 3, 4], start_time=time(8), end_time=time(17), start_date=date(2026, 11, 30), end_date=date(2026, 12, 4))
        data.update(changes)
        return RoutineCommitment(**data)

    def test_all_sections_render_and_private_no_cache(self):
        for section in ('personal', 'behavior', 'habits', 'academic', 'goals', 'evolution'):
            response = self.client.get(reverse('accounts:profile_section', args=[section]))
            self.assertEqual(response.status_code, 200)
            self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(self.client.get(reverse('accounts:routine_create')).status_code,200)
        self.assertRedirects(self.client.get(reverse('accounts:routine')),reverse('calendar_app:index')+'?view=routine')
        self.assertRedirects(self.client.get(reverse('accounts:routine_assistant')),reverse('assistant:index')+'?entry=routine')
        self.assertFalse(RoutineDraft.objects.exists())

    def test_progress_does_not_count_defaults_as_declared_habits(self):
        setup = profile_progress(self.user)
        self.assertEqual(next(s for s in setup['steps'] if s['key']=='habits')['state'], 'Pendente')
        self.assertFalse(setup['complete'])
        self.assertEqual(next(s for s in setup['steps'] if s['key']=='personal')['state'], 'Concluído')

    def test_partial_behavior_resume_and_original_answers_reused(self):
        url = reverse('accounts:profile_section', args=['behavior'])
        learning=reverse('accounts:profile_section',args=['learning'])+'?q=2'
        self.assertEqual(self.client.post(learning, {'value':'as_vezes'}).status_code, 302)
        self.assertEqual(StudyStyleAnswer.objects.filter(user=self.user).count(), 1)
        response = self.client.get(learning)
        self.assertEqual(response.context['form'].initial['value'], 'as_vezes')
        self.assertEqual(self.client.post(url+'?q=1', {'value':'4'}).status_code, 302)
        self.assertEqual(BehavioralAnswer.objects.get(user=self.user, question_key='B01').value, 4)
        self.assertEqual(StudyStyleAnswer.objects.filter(user=self.user).count(), 1)
        self.assertEqual(next(s for s in profile_progress(self.user)['steps'] if s['key']=='behavior')['done'], 1)
        self.assertEqual(next(s for s in profile_progress(self.user)['steps'] if s['key']=='learning')['done'], 1)
        self.assertEqual(ProfileObservation.objects.filter(user=self.user, section='behavior').count(), 1)

    def test_invalid_behavior_does_not_persist(self):
        response = self.client.post(reverse('accounts:profile_section', args=['behavior'])+'?q=1', {'value':'99'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertFalse(BehavioralAnswer.objects.exists())

    def test_partial_habits_preserves_other_profile_and_legacy_limits(self):
        self.profile.preferred_study_minutes = 45; self.profile.study_goal = 'Objetivo anterior'; self.profile.habits={'frequency':'4'};self.profile.save()
        response = self.client.post(reverse('accounts:profile_section', args=['habits']), {'environment':'Biblioteca'})
        self.assertEqual(response.status_code, 302, getattr(response, 'context', None))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.preferred_study_minutes, 45)
        self.assertEqual(self.profile.study_goal, 'Objetivo anterior')
        self.assertEqual(self.profile.habits['frequency'], '4')
        self.assertEqual(self.profile.habits['environment'], 'Biblioteca')
        self.assertEqual(next(s for s in profile_progress(self.user)['steps'] if s['key']=='habits')['state'], 'Em andamento')

    def test_dismiss_and_resume_are_owned_and_post_only(self):
        url = reverse('accounts:setup_visibility')
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url, {'action':'dismiss', 'user':self.other.pk})
        self.assertTrue(profile_progress(self.user)['dismissed'])
        self.assertFalse(profile_progress(self.other)['dismissed'])
        self.assertNotContains(self.client.get('/'), 'id="setup-title"')
        self.client.post(url, {'action':'resume'})
        self.assertContains(self.client.get('/'), 'id="setup-title"')

    def test_complete_profile_switches_to_real_daily_empty_summary(self):
        for q in ALL_QUESTIONS:
            if q['id'].startswith(('B','P')):
                BehavioralAnswer.objects.create(user=self.user, question_key=q['id'], value=3)
            else:
                v = q['opcoes'][0]['codigo']
                StudyStyleAnswer.objects.create(user=self.user, question_key=q['id'], value=[v] if q['tipo']=='multipla' else v)
        self.profile.habits = dict(peak_shift='no_preference', formats=['reading'], environment='Casa')
        self.profile.routine_reviewed_at = timezone.now()
        self.profile.education_level = 'independent'; self.profile.study_goal = 'Estudar matemática'; self.profile.save()
        self.assertTrue(profile_progress(self.user)['complete'])
        response = self.client.get('/')
        self.assertContains(response, 'id="daily-title"')
        self.assertContains(response, 'Seu dia ainda está livre de registros.')
        self.assertNotContains(response, 'id="setup-title"')

    def test_manual_creation_confirmation_and_isolation(self):
        data = dict(title='Trabalho', kind='work', weekdays=['0'], start_time='08:00', end_time='17:00', start_date='2026-11-30', end_date='2026-12-07')
        url = reverse('accounts:routine_create')
        self.assertEqual(self.client.post(url, data).status_code, 200)
        self.assertFalse(Event.objects.exists())
        response = self.client.post(url, dict(data, confirm='on', user=self.other.pk))
        self.assertEqual(response.status_code, 302)
        series = RoutineCommitment.objects.get()
        self.assertEqual(series.user, self.user)
        self.assertEqual(series.occurrences.count(), 2)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('accounts:routine_edit', args=[series.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('accounts:routine_delete', args=[series.pk])).status_code, 404)

    def test_conflicts_atomic_and_duplicate_prevention(self):
        series = save_series(self.series())
        self.assertEqual(Event.objects.count(), 5)
        with self.assertRaises(ValidationError): save_series(self.series())
        with self.assertRaises(ValidationError): save_series(self.series(title='Outro compromisso'))
        self.assertEqual(Event.objects.count(), 5)
        series.start_time = time(7)
        save_series(series)
        self.assertEqual(Event.objects.count(), 5)

    def test_overnight_spans_next_day(self):
        series = save_series(self.series(title='Sono', kind='sleep', start_time=time(23), end_time=time(7), weekdays=[0]))
        occurrence = series.occurrences.get()
        self.assertEqual(occurrence.end-occurrence.start, timedelta(hours=8))
        self.assertEqual(timezone.localtime(occurrence.end).date(), date(2026,12,1))

    def test_single_occurrence_edits_and_deletions_survive_series_update(self):
        series = save_series(self.series())
        event = series.occurrences.first()
        self.client.post(reverse('calendar_app:event_delete', args=[event.pk]))
        self.assertTrue(RoutineException.objects.filter(series=series, date=event.routine_date).exists())
        other = series.occurrences.first()
        other.title = 'Alteração individual'; other.routine_override=True; other.save()
        series.title='Novo trabalho'; save_series(series)
        self.assertEqual(series.occurrences.count(), 4)
        other.refresh_from_db(); self.assertEqual(other.title, 'Alteração individual')
        remove_series(series)
        self.assertEqual(Event.objects.count(), 1)
        other.refresh_from_db(); self.assertIsNone(other.routine_series_id)

    def test_local_ambiguity_does_not_invent_days_and_followup_resolves(self):
        rows, questions = local_interpret([{'text':'Trabalho das 8h às 17h e tenho faculdade das 19h às 22h30.'}], [])
        self.assertEqual(len(rows), 2)
        self.assertTrue(questions)
        self.assertTrue(all(r['weekdays']==[] for r in rows))
        rows, questions = local_interpret([{'text':'De segunda a sexta'}], rows)
        self.assertEqual(rows[0]['weekdays'], [0,1,2,3,4])
        self.assertEqual(rows[1]['end_time'], '22:30')
        self.assertFalse(questions)

    def test_assisted_flow_no_events_until_explicit_confirm(self):
        url=reverse('accounts:routine_assistant')
        self.client.post(url, {'action':'interpret','text':'Trabalho de segunda a sexta das 8h às 17h.', 'version':'1'})
        draft=RoutineDraft.objects.get(user=self.user)
        self.assertFalse(Event.objects.exists())
        self.assertFalse(LLMCall.objects.exists())
        self.assertRedirects(self.client.get(url),reverse('assistant:index')+'?entry=routine')
        data={'action':'confirm', 'version':str(draft.version),'form-TOTAL_FORMS':'1','form-INITIAL_FORMS':'1',
            'form-0-title':'Trabalho','form-0-kind':'work','form-0-weekdays':['0','1','2','3','4'],
            'form-0-start_time':'08:00','form-0-end_time':'17:00','form-0-start_date':'2026-11-30','form-0-end_date':'2026-12-04'}
        self.assertEqual(self.client.post(url,data).status_code,200)
        self.assertFalse(Event.objects.exists())
        response=self.client.post(url,dict(data,confirmed='yes'))
        self.assertEqual(response.status_code,302, getattr(response,'context',None))
        self.assertEqual(Event.objects.count(),5)
        self.client.post(url,dict(data,confirmed='yes'))
        self.assertEqual(Event.objects.count(),5)
        draft.refresh_from_db(); self.assertEqual(draft.history,[])
        self.assertEqual(draft.original_description,'')

    def test_confirm_batch_rolls_back_all_on_conflict_or_stale_version(self):
        draft=RoutineDraft.objects.create(user=self.user)
        row=dict(title='Trabalho',kind='work',weekdays=[0],start_time=time(8),end_time=time(17),start_date=date(2026,11,30),end_date=date(2026,12,4))
        with self.assertRaises(ValidationError): confirm_draft(self.user,draft,[row],99,'',False)
        with self.assertRaises(ValidationError): confirm_draft(self.user,draft,[row,dict(row,title='Conflito')],1,'',False)
        self.assertFalse(Event.objects.exists()); self.assertFalse(RoutineCommitment.objects.exists())
        draft.refresh_from_db(); self.assertEqual(draft.status,'draft')

    def test_raw_description_is_opt_in_and_can_be_erased(self):
        url=reverse('accounts:routine')
        self.client.post(url,{'description':'Descrição privada'})
        self.profile.refresh_from_db(); self.assertEqual(self.profile.routine_description,'')
        self.client.post(url,{'description':'Descrição privada','retain':'on'})
        self.profile.refresh_from_db(); self.assertEqual(self.profile.routine_description,'Descrição privada')
        self.client.post(url,{'description':'Descrição privada'})
        self.profile.refresh_from_db(); self.assertEqual(self.profile.routine_description,'')

    @patch('apps.calendar_app.routine_interpreter.complete')
    def test_gateway_only_when_requested_and_records_separate_component(self, gateway):
        gateway.return_value={'commitments':[], 'questions':['Quais dias da semana?']}
        url=reverse('accounts:routine_assistant')
        self.client.post(url,{'action':'interpret','text':'Tenho aulas à noite','version':'1'})
        gateway.assert_not_called()
        draft=RoutineDraft.objects.get(user=self.user)
        response=self.client.post(url,{'action':'interpret','text':'Ainda não sei os horários','use_external':'on','version':draft.version})
        self.assertEqual(response.status_code,302)
        gateway.assert_called_once()
        self.assertEqual(gateway.call_args.args[1], 'routine_setup')
        self.assertEqual(Interaction.objects.get().intent,'routine_setup')
        self.assertFalse(Event.objects.exists())

    def test_csrf_authentication_and_no_client_selected_owner(self):
        strict=Client(enforce_csrf_checks=True); strict.force_login(self.user)
        for name in ('routine_create','routine_assistant','setup_visibility'):
            self.assertEqual(strict.post(reverse('accounts:'+name),{}).status_code,403)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('accounts:routine_assistant')).status_code,302)

    def test_context_retrieval_is_bounded_owned_and_does_not_predict(self):
        self.profile.habits={'environment':'Biblioteca'}; self.profile.save()
        other=StudentProfile.objects.create(user=self.other,habits={'environment':'PRIVADO'})
        self.assertEqual(personalization_context(self.user,'habits')['data']['environment'],'Biblioteca')
        self.assertIsNone(personalization_context(self.user,'execution')['actual_minutes'])
        self.assertEqual(personalization_context(self.user,'execution')['inferences'],[])
        with self.assertRaises(ValueError): personalization_context(self.user,'everything')

    @override_settings(AGENT_PROVIDER='openai', AGENT_EXTERNAL_CALLS_ENABLED=True, OPENAI_API_KEY='not-a-real-key', AGENT_MODEL='gpt-6-luna')
    @patch('apps.assistant.providers._post')
    def test_gateway_metering_is_real_ledger_with_mocked_transport(self, transport):
        from apps.assistant.models import ModelPrice, CreditPurchase, AgentPolicy
        ModelPrice.objects.create(model='gpt-6-luna',version='test',input_per_million='.1',cached_per_million='.01',output_per_million='.2')
        CreditPurchase.objects.create(amount_usd=5,reference='synthetic-test-credit')
        AgentPolicy.current()
        self.profile.habits={'environment':'SECRET-NOT-NEEDED-IN-REQUEST'}; self.profile.save()
        transport.return_value={'status':'completed','usage':{'input_tokens':50,'output_tokens':20},'output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'commitments':[],'questions':['Quais os horários?']})}]}]}
        response=self.client.post(reverse('accounts:routine_assistant'),{'action':'interpret','text':'Tenho aulas à noite','use_external':'on','version':'1'})
        self.assertEqual(response.status_code,302)
        call=LLMCall.objects.get()
        self.assertEqual(call.component,'routine_setup')
        self.assertEqual(call.status,'succeeded')
        self.assertEqual((call.input_tokens,call.output_tokens),(50,20))
        self.assertIsNotNone(call.cost_usd)
        self.assertNotIn('SECRET-NOT-NEEDED',str(transport.call_args))
        self.assertFalse(Event.objects.exists())

    def test_external_disabled_preserves_manual_fallback(self):
        response=self.client.post(reverse('accounts:routine_assistant'),{'action':'interpret','text':'Tenho aulas à noite','use_external':'on','version':'1'})
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'continuar manualmente')
        self.assertFalse(LLMCall.objects.exists())
        self.assertFalse(Event.objects.exists())

    def test_existing_calendar_form_marks_single_occurrence_override(self):
        from apps.calendar_app.forms import EventForm
        series=save_series(self.series())
        event=series.occurrences.first()
        form=EventForm({'title':'Trabalho excepcional','category':'personal','start':'2026-11-30T09:00','end':'2026-11-30T16:00','status':'planned'},instance=event,user=self.user)
        self.assertTrue(form.is_valid(),form.errors)
        event=form.save()
        self.assertTrue(event.routine_override)
        series.title='Série atualizada';save_series(series)
        event.refresh_from_db();self.assertEqual(event.title,'Trabalho excepcional')

    @patch('apps.calendar_app.routine_interpreter.complete')
    def test_inflight_draft_prevents_duplicate_call_and_confirmation(self, gateway):
        draft=RoutineDraft.objects.create(user=self.user,status='interpreting')
        response=self.client.post(reverse('accounts:routine_assistant'),{'action':'interpret','text':'Tenho aulas à noite','use_external':'on','version':'1'})
        self.assertContains(response,'já está em andamento')
        gateway.assert_not_called()
        self.assertEqual(RoutineDraft.objects.count(),1)
        with self.assertRaises(ValidationError): confirm_draft(self.user,draft,[],1,'',False)
        self.assertFalse(Event.objects.exists())
