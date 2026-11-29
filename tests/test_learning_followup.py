from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase,Client,override_settings
from django.urls import reverse
from django.utils import timezone
from apps.accounts.models import StudentProfile
from apps.accounts.evolution import metrics
from apps.assistant.models import Conversation,Message,Interaction,LearningDemand
from apps.assistant.orchestrator import plan_response
from apps.assistant.actions import confirm_proposal
from apps.calendar_app.models import Event,ClassReflection,ReviewRecommendation,ReviewAttempt,RoutineCommitment,ExecutionRecord
from apps.calendar_app.learning import save_reflection,review_candidate,confirm_review,complete_review,start_activity
from apps.calendar_app.routine_services import save_series,remove_series
from apps.planner.models import AvailabilityWindow
from tests.test_agent import planning_facts


@override_settings(AGENT_PROVIDER='local',AGENT_EXTERNAL_CALLS_ENABLED=False)
class LearningFollowupTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('followup','followup@example.invalid')
        self.other=get_user_model().objects.create_user('followup-other','followup-other@example.invalid')
        StudentProfile.objects.create(user=self.user)
        self.client.force_login(self.user)
        now=timezone.now()
        self.lesson=Event.objects.create(user=self.user,title='Aula de cálculo',category='class',start=now-timedelta(hours=3),end=now-timedelta(hours=1))
        for day in range(7):AvailabilityWindow.objects.create(user=self.user,weekday=day,start_time='09:00',end_time='11:00')

    def recommendation(self):
        reflection=save_reflection(self.user,self.lesson.pk,{'content':'Limites','comprehension':2,'wants_review':True})
        return reflection.reviews.get()

    def confirmed(self):
        review=self.recommendation();candidate=review_candidate(review)
        event=confirm_review(self.user,review.pk,review.updated_at.isoformat(),candidate[0].isoformat())
        review.refresh_from_db();return review,event

    def test_optional_reflection_does_not_invent_values(self):
        result=save_reflection(self.user,self.lesson.pk,{'notes':'Somente uma observação.'})
        self.assertIsNone(result.comprehension);self.assertIsNone(result.concentration)
        self.assertFalse(ReviewRecommendation.objects.exists());self.assertEqual(Event.objects.count(),1)

    def test_future_lesson_cannot_have_post_class_record(self):
        self.lesson.start=timezone.now()+timedelta(hours=1);self.lesson.end=timezone.now()+timedelta(hours=2);self.lesson.save()
        with self.assertRaises(ValidationError):save_reflection(self.user,self.lesson.pk,{'wants_review':True})

    def test_repeated_reflection_keeps_one_pending_review_and_no_event(self):
        for _ in range(2):self.recommendation()
        self.assertEqual(ClassReflection.objects.count(),1);self.assertEqual(ReviewRecommendation.objects.count(),1)
        self.assertEqual(Event.objects.count(),1)

    def test_confirmation_is_explicit_idempotent_and_within_declared_availability(self):
        review,event=self.confirmed();again=confirm_review(self.user,review.pk,'old-version','old-start')
        self.assertEqual(event.pk,again.pk);self.assertEqual(Event.objects.filter(category='study').count(),1)
        self.assertEqual(timezone.localtime(event.start).hour,9)
        self.assertIsNone(event.actual_minutes)

    def test_no_declared_availability_does_not_fill_empty_calendar(self):
        AvailabilityWindow.objects.filter(user=self.user).delete()
        review=self.recommendation();self.assertIsNone(review_candidate(review))
        with self.assertRaises(ValidationError):confirm_review(self.user,review.pk,review.updated_at.isoformat(),'')
        self.assertEqual(Event.objects.count(),1)

    def test_changed_calendar_requires_new_confirmation(self):
        review=self.recommendation();candidate=review_candidate(review)
        Event.objects.create(user=self.user,title='Conflito',start=candidate[0],end=candidate[1])
        with self.assertRaises(ValidationError):confirm_review(self.user,review.pk,review.updated_at.isoformat(),candidate[0].isoformat())
        self.assertFalse(Event.objects.filter(source='planner').exists())

    def test_review_view_roundtrips_the_exact_version_and_start(self):
        review=self.recommendation();url=reverse('calendar_app:learning_review',args=[review.pk])
        response=self.client.get(url)
        self.assertContains(response,'Confirmar e adicionar revisão')
        response=self.client.post(url,{'action':'confirm','confirm':'yes','version':response.context['proposal_version'],'start':response.context['candidate_start']})
        self.assertEqual(response.status_code,302);review.refresh_from_db();self.assertIsNotNone(review.event_id)

    def test_review_results_create_only_a_next_proposal(self):
        review,event=self.confirmed()
        complete_review(self.user,review.pk,{'retrieval':'independent','explanation':'independent'},propose_next=True)
        event.refresh_from_db();self.assertEqual(event.status,'done');self.assertIsNone(event.actual_minutes)
        self.assertEqual(ReviewAttempt.objects.count(),1)
        next_review=ReviewRecommendation.objects.get(previous=review)
        self.assertGreater(next_review.interval_days,review.interval_days);self.assertIsNone(next_review.event_id)
        self.assertEqual(Event.objects.filter(category='study').count(),1)
        complete_review(self.user,review.pk,{'retrieval':'not_yet'},propose_next=True)
        self.assertEqual(ReviewAttempt.objects.count(),1);self.assertEqual(ReviewRecommendation.objects.count(),2)

    def test_failed_retrieval_shortens_interval_without_diagnosis(self):
        review,event=self.confirmed();review.interval_days=8;review.save()
        complete_review(self.user,review.pk,{'retrieval':'not_yet'},actual_minutes=20)
        next_review=ReviewRecommendation.objects.get(previous=review)
        self.assertLess(next_review.interval_days,8);event.refresh_from_db();self.assertEqual(event.actual_minutes,20)

    def test_invalid_exercise_counts_roll_back_all_changes(self):
        review,event=self.confirmed()
        with self.assertRaises(ValidationError):complete_review(self.user,review.pk,{'correct':8,'attempted':3})
        self.assertFalse(ReviewAttempt.objects.exists());event.refresh_from_db();self.assertEqual(event.status,'planned')

    def test_reviews_are_private_and_csrf_protected(self):
        review=self.recommendation();url=reverse('calendar_app:learning_review',args=[review.pk])
        self.client.force_login(self.other);self.assertEqual(self.client.get(url).status_code,404)
        self.assertEqual(self.client.post(reverse('calendar_app:reflect_class',args=[self.lesson.pk]),{}).status_code,404)
        client=Client(enforce_csrf_checks=True);client.force_login(self.user)
        self.assertEqual(client.post(url,{'action':'confirm','confirm':'yes'}).status_code,403)

    def test_start_is_an_explicit_timestamp_and_idempotent(self):
        event=Event.objects.create(user=self.user,title='Estudo',start=timezone.now()+timedelta(days=1),end=timezone.now()+timedelta(days=1,hours=1))
        start_activity(self.user,event.pk);event.refresh_from_db();first=event.actual_started_at
        start_activity(self.user,event.pk);event.refresh_from_db()
        self.assertEqual(first,event.actual_started_at);self.assertIsNone(event.actual_minutes)
        self.assertEqual(ExecutionRecord.objects.filter(event=event,action='start').count(),1)

    def test_previews_and_replans_share_one_demand(self):
        chat=Conversation.objects.create(user=self.user,context=planning_facts())
        run=Interaction.objects.create(message=Message.objects.create(conversation=chat,role='user',text='Plano'))
        plan_response(run,chat);latest=plan_response(run,chat)
        proposal,_=confirm_proposal(self.user,latest['proposal_id'])
        plan_response(run,chat,replan=True)
        self.assertEqual(LearningDemand.objects.filter(user=self.user).count(),1)
        self.assertEqual(proposal.study_plan.demand_id,proposal.demand_id)
        self.assertEqual(metrics(self.user)['demand_count'],1)
        self.assertIsNone(proposal.demand.known_on)

    def test_unknown_start_and_time_are_not_inferred(self):
        data=metrics(self.user)
        self.assertIsNone(data['average_start_lead_days']);self.assertIsNone(data['reported_minutes'])
        self.assertEqual(data['start_observations'],0)

    def test_exam_awareness_is_optional_private_and_does_not_change_registration(self):
        exam=Event.objects.create(user=self.user,title='Prova',category='exam',start=timezone.now()+timedelta(days=4),end=timezone.now()+timedelta(days=4,hours=1))
        demand=LearningDemand.objects.get(source_event=exam)
        original=demand.registered_at
        url=reverse('calendar_app:awareness',args=[exam.pk])
        known=timezone.localdate()-timedelta(days=3)
        self.client.post(url,{'known_on':known.isoformat()})
        demand.refresh_from_db();self.assertEqual(demand.known_on,known);self.assertEqual(demand.registered_at,original)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url,{'known_on':''}).status_code,404)
        demand.refresh_from_db();self.assertEqual(demand.known_on,known)

    def test_weekly_followup_uses_only_own_records_and_declared_capacity(self):
        from apps.academics.followup import weekly_followup
        AvailabilityWindow.objects.filter(user=self.user).delete()
        Event.objects.create(user=self.other,title='Avaliação privada',category='exam',start=timezone.now()+timedelta(days=2),end=timezone.now()+timedelta(days=2,hours=1))
        save_reflection(self.user,self.lesson.pk,{'content':'Limites','comprehension':1,'wants_review':True})
        result=weekly_followup(self.user)
        self.assertEqual(result['deadlines'],[]);self.assertTrue(result['no_free_capacity'])
        self.assertEqual(result['pending_reviews'],1);self.assertEqual(len(result['difficulties']),1)
        page=self.client.get(reverse('academics:index'))
        self.assertContains(page,'Acompanhamento da semana');self.assertNotContains(page,'Avaliação privada')

    def test_completion_change_uses_reported_outcomes_and_exposes_small_samples(self):
        from apps.accounts.evolution import completion_trend
        self.assertFalse(completion_trend(self.user)['enough'])
        for days,status in [(10,'done'),(11,'done'),(12,'done'),(2,'done'),(3,'missed'),(4,'deferred'),(5,'planned'),(6,'partial')]:
            start=timezone.now()-timedelta(days=days)
            Event.objects.create(user=self.user,title='Estudo',category='study',start=start,end=start+timedelta(minutes=25),status=status)
        result=completion_trend(self.user)
        self.assertTrue(result['decline']);self.assertEqual(result['recent'],{'recorded':4,'done':1,'unknown':1})
        from apps.academics.followup import weekly_followup
        self.assertEqual(weekly_followup(self.user)['recorded'],7)
        from apps.assistant.user_context import snapshot
        context=snapshot(self.user,Conversation.objects.create(user=self.user),'planning')
        self.assertTrue(context['learning']['observed_behavior']['completion_trend']['decline'])
        self.assertIsNone(context['learning']['observed_behavior']['average_start_lead_days'])

    def test_reported_subject_difficulty_adjusts_initial_review_with_explicit_rationale(self):
        from apps.academics.models import Semester,Subject
        semester=Semester.objects.create(user=self.user,name='Atual',end_date=timezone.localdate()+timedelta(days=30))
        subject=Subject.objects.create(user=self.user,semester=semester,name='Cálculo',difficulty=5)
        self.lesson.subject=subject;self.lesson.save()
        reflection=save_reflection(self.user,self.lesson.pk,{'wants_review':True})
        review=reflection.reviews.get()
        self.assertEqual(review.interval_days,2)
        self.assertIn('não mede complexidade objetiva',review.rationale['reason'])

    def test_routine_edits_and_removal_preserve_post_class_observations(self):
        self.lesson.delete()  # This journey creates its own lessons; avoid a clock-dependent collision with the unrelated fixture.
        first=timezone.localdate()-timedelta(days=2)
        series=save_series(RoutineCommitment(user=self.user,title='Aula habitual',kind='class',weekdays=list(range(7)),start_time='06:00',end_time='07:00',start_date=first,end_date=first+timedelta(days=4)))
        event=series.occurrences.order_by('start').first()
        reflection=save_reflection(self.user,event.pk,{'comprehension':3})
        series.start_time=__import__('datetime').time(7);series.end_time=__import__('datetime').time(8);save_series(series)
        self.assertTrue(ClassReflection.objects.filter(pk=reflection.pk).exists())
        remove_series(series)
        event.refresh_from_db();self.assertIsNone(event.routine_series_id)
        self.assertTrue(ClassReflection.objects.filter(pk=reflection.pk).exists())

    def test_completed_questionnaire_opens_results_and_allows_explicit_edit(self):
        from apps.accounts.questionnaires import SETS,options
        from apps.accounts.questionnaire_views import save_answer
        for q in SETS['learning']:
            value=options(q)[0][0]
            save_answer(self.user,'learning',q['id'],[value] if q.get('tipo')=='multipla' else value)
        url=reverse('accounts:profile_section',args=['learning'])
        response=self.client.get(url);self.assertTrue(response.context['show_results']);self.assertNotContains(response,'id="quiz-form"')
        response=self.client.get(url+'?q=1');self.assertFalse(response.context['show_results']);self.assertContains(response,'id="quiz-form"')

    def plan(self):
        from apps.study_plans.models import StudyPlan
        return StudyPlan.objects.create(user=self.user,name='Meta de teste',objective='Preparar prova',start_date=timezone.localdate(),deadline=timezone.localdate()+timedelta(days=8))

    def test_manual_goal_records_one_demand_and_awareness_is_optional_and_separate(self):
        plan=self.plan();self.assertIsNotNone(plan.demand_id);self.assertIsNone(plan.demand.known_on)
        original=plan.demand.registered_at
        url=reverse('study_plans:awareness',args=[plan.pk])
        self.client.post(url,{'known_on':(timezone.localdate()+timedelta(days=1)).isoformat()})
        plan.demand.refresh_from_db();self.assertIsNone(plan.demand.known_on)
        known=timezone.localdate()-timedelta(days=4)
        self.client.post(url,{'known_on':known.isoformat()})
        plan.demand.refresh_from_db();self.assertEqual(plan.demand.known_on,known);self.assertEqual(plan.demand.registered_at,original)
        self.client.force_login(self.other);self.assertEqual(self.client.post(url,{'known_on':known.isoformat()}).status_code,404)

    def test_assessment_and_related_ai_plan_share_one_demand(self):
        from apps.academics.models import Semester,Subject
        first=timezone.localdate();semester=Semester.objects.create(user=self.user,name='Atual',start_date=first,end_date=first+timedelta(days=90))
        subject=Subject.objects.create(user=self.user,semester=semester,name='Cálculo')
        exam=Event.objects.create(user=self.user,subject=subject,title='Prova de cálculo',category='exam',start=timezone.now()+timedelta(days=6),end=timezone.now()+timedelta(days=6,hours=1))
        chat=Conversation.objects.create(user=self.user,context={**planning_facts(),'objective':'Preparar Cálculo'})
        run=Interaction.objects.create(message=Message.objects.create(conversation=chat,role='user',text='Prepare a prova'))
        response=plan_response(run,chat);proposal,_=confirm_proposal(self.user,response['proposal_id'])
        self.assertEqual(proposal.demand_id,exam.learning_demand.pk)
        self.assertEqual(LearningDemand.objects.filter(user=self.user).count(),1)

    def test_start_lead_uses_explicit_start_and_never_the_scheduled_date(self):
        from apps.study_plans.models import StudyTask
        plan=self.plan();task=StudyTask.objects.create(user=self.user,plan=plan,title='Estudo',due_date=plan.deadline)
        event=Event.objects.create(user=self.user,study_task=task,title='Estudo',start=timezone.now()+timedelta(days=3),end=timezone.now()+timedelta(days=3,hours=1))
        self.assertEqual(metrics(self.user)['start_observations'],0)
        start_activity(self.user,event.pk)
        result=metrics(self.user);self.assertEqual(result['start_observations'],1)
        self.assertEqual(result['average_start_lead_days'],8)
        self.assertEqual(result['known_early_observations'],0)
        self.assertFalse(result['late_known_pattern_available'])

    def test_time_comparison_only_pairs_sessions_with_reported_time(self):
        now=timezone.now()
        Event.objects.create(user=self.user,title='Conhecido',start=now-timedelta(hours=4),end=now-timedelta(hours=3),actual_minutes=40)
        Event.objects.create(user=self.user,title='Desconhecido',start=now-timedelta(hours=2),end=now-timedelta(hours=1))
        result=metrics(self.user)
        self.assertEqual(result['time_observations'],1);self.assertEqual(result['paired_planned_minutes'],60);self.assertEqual(result['reported_minutes'],40)

    def test_research_preparation_requires_current_recorded_consent(self):
        import json
        from apps.accounts.learning_dataset import research_rows
        self.plan();self.assertEqual(research_rows(self.user),[])
        profile=StudentProfile.objects.get(user=self.user);profile.data_consent=True;profile.data_consent_at=timezone.now();profile.save()
        rows=research_rows(self.user);self.assertEqual(len(rows),1)
        self.assertNotIn(self.user.email,json.dumps(rows));self.assertNotIn('Preparar prova',json.dumps(rows))
        profile.data_consent=False;profile.save(update_fields=['data_consent'])
        self.assertEqual(research_rows(self.user),[])

    def test_concrete_exercise_errors_prevent_increasing_review_interval(self):
        review,event=self.confirmed();review.interval_days=8;review.save()
        complete_review(self.user,review.pk,{'retrieval':'independent','correct':1,'attempted':8})
        self.assertLess(ReviewRecommendation.objects.get(previous=review).interval_days,8)

    def test_routine_links_centralize_in_agenda_and_main_assistant(self):
        self.assertRedirects(self.client.get(reverse('accounts:routine')),reverse('calendar_app:index')+'?view=routine')
        self.assertRedirects(self.client.get(reverse('accounts:routine_assistant')),reverse('assistant:index')+'?entry=routine')
        response=self.client.get(reverse('calendar_app:index')+'?view=routine')
        self.assertContains(response,'routine-configuration');self.assertContains(response,'Organizar minha rotina com IA')
        self.assertContains(response,'href="/assistente/?entry=routine"')

    def test_deleting_scheduled_review_dismisses_recommendation_without_duplicate(self):
        review,event=self.confirmed();event.delete();review.refresh_from_db()
        self.assertIsNone(review.event_id);self.assertEqual(review.status,'dismissed')

    def test_latest_manual_plan_updates_demand_deadline_and_reopen_state(self):
        plan=self.plan();initial=plan.demand.initial_deadline
        plan.deadline+=timedelta(days=3);plan.status='completed';plan.save();plan.demand.refresh_from_db()
        self.assertEqual(plan.demand.deadline,plan.deadline);self.assertEqual(plan.demand.initial_deadline,initial)
        self.assertEqual(plan.demand.status,'completed')
        plan.status='active';plan.save();plan.demand.refresh_from_db();self.assertEqual(plan.demand.status,'active')

    def test_deleting_started_session_keeps_explicit_start_observation(self):
        from apps.study_plans.models import StudyTask
        plan=self.plan();task=StudyTask.objects.create(user=self.user,plan=plan,title='Etapa',due_date=plan.deadline)
        event=Event.objects.create(user=self.user,study_task=task,title='Etapa',start=timezone.now()+timedelta(days=1),end=timezone.now()+timedelta(days=1,hours=1))
        start_activity(self.user,event.pk);event.delete()
        result=metrics(self.user)
        self.assertEqual(result['start_observations'],1);self.assertEqual(result['average_start_lead_days'],8)

    def test_declining_review_only_dismisses_pending_proposal(self):
        review=self.recommendation()
        save_reflection(self.user,self.lesson.pk,{'wants_review':False})
        review.refresh_from_db();self.assertEqual(review.status,'dismissed');self.assertEqual(Event.objects.count(),1)

    def test_early_completed_session_with_recorded_start_is_in_time_comparison(self):
        review,event=self.confirmed();start_activity(self.user,event.pk)
        complete_review(self.user,review.pk,{'retrieval':'independent'},actual_minutes=20)
        result=metrics(self.user)
        self.assertEqual(result['reported_minutes'],20);self.assertEqual(result['paired_planned_minutes'],25)
