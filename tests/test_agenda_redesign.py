from datetime import datetime, time, timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.calendar_app.models import Event, RoutineCommitment
from apps.calendar_app.routine_services import save_series
from apps.study_plans.models import DailyGoal, StudyPlan, StudyTask


class AgendaRedesignTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('redesign', 'redesign@example.invalid')
        self.client.force_login(self.user)
        self.day = timezone.localdate() + timedelta(days=2)
        self.start = timezone.make_aware(datetime.combine(self.day, time(9)))
        self.plan = StudyPlan.objects.create(user=self.user, name='Limites', objective='Praticar',
            start_date=self.day-timedelta(days=10), deadline=self.day+timedelta(days=10))
        self.task = StudyTask.objects.create(user=self.user, plan=self.plan, title='Lista', due_date=self.day)
        self.goal = DailyGoal.objects.create(user=self.user, task=self.task, date=self.day)

    def event(self, **changes):
        values = dict(user=self.user, title='Lista', category='study', start=self.start,
            end=self.start+timedelta(hours=1), flexible=True)
        values.update(changes)
        return Event.objects.create(**values)

    def test_unscheduled_task_edit_syncs_goal_date(self):
        self.task.due_date += timedelta(days=1)
        self.task.save()
        self.goal.refresh_from_db()
        self.assertEqual(self.goal.date, self.task.due_date)

    def test_series_change_preserves_past_occurrence_ids_and_times(self):
        today = timezone.localdate()
        series = save_series(RoutineCommitment(user=self.user, title='Trabalho', kind='work',
            weekdays=list(range(7)), start_time=time(7), end_time=time(8),
            start_date=today-timedelta(days=2), end_date=today+timedelta(days=3)))
        past = list(series.occurrences.filter(start__lt=timezone.now()).values_list('pk', 'start', 'end'))
        series.start_time = time(6)
        save_series(series)
        for pk, start, end in past:
            row = Event.objects.get(pk=pk)
            self.assertEqual((row.start, row.end), (start, end))

    def test_goal_linked_to_session_not_listed_as_second_obligation(self):
        self.event(study_task=self.task)
        response = self.client.get('/agenda/', {'date': self.day})
        self.assertEqual(len(response.context['daily_goals']), 0)
        self.assertEqual(response.context['stats']['total'], 1)

    def test_goal_filters_and_unscheduled_list_do_not_duplicate(self):
        for mode, count in [('all', 1), ('study', 1), ('pending', 1), ('done', 0), ('commitments', 0)]:
            response = self.client.get('/agenda/', {'date': self.day, 'filter': mode})
            self.assertEqual(len(response.context['daily_goals']), count)
            self.assertEqual(len(response.context['unscheduled']), 0)

    def test_overdue_goal_remains_accessible_as_one_unscheduled_task(self):
        response=self.client.get('/agenda/',{'date':self.day+timedelta(days=1)})
        self.assertEqual(len(response.context['daily_goals']),0)
        self.assertEqual([task.pk for task in response.context['unscheduled']],[self.task.pk])

    def test_moving_session_to_another_day_moves_goal_without_rewriting_deadline(self):
        from apps.calendar_app.execution import move_event
        self.task.due_date=self.day+timedelta(days=3);self.task.save()
        event=self.event(study_task=self.task)
        new_start=self.start+timedelta(days=1)
        move_event(self.user,event.pk,new_start,new_start+timedelta(hours=1),event.updated_at.isoformat())
        self.goal.refresh_from_db();self.task.refresh_from_db();self.plan.refresh_from_db()
        self.assertEqual(self.goal.date,self.day+timedelta(days=1))
        self.assertEqual(self.task.due_date,self.day+timedelta(days=3))
        self.assertEqual(self.plan.deadline,self.day+timedelta(days=10))
        old=self.client.get('/agenda/',{'date':self.day})
        new=self.client.get('/agenda/',{'date':self.day+timedelta(days=1)})
        self.assertEqual(len(old.context['activities']),0)
        self.assertEqual(len(new.context['activities']),1)
        self.assertEqual(len(new.context['daily_goals']),0)
        self.task.title='Etapa renomeada pelo plano';self.task.save()
        self.goal.refresh_from_db();event.refresh_from_db()
        self.assertEqual(event.title,self.task.title)
        self.assertEqual(self.goal.date,self.day+timedelta(days=1))

    def test_next_objective_excludes_overdue_plan(self):
        old = StudyPlan.objects.create(user=self.user, name='Vencido', objective='Antigo',
            start_date=self.day-timedelta(days=10), deadline=self.day-timedelta(days=1))
        response = self.client.get('/agenda/', {'date': self.day})
        self.assertEqual(response.context['next_plan'], self.plan)
        self.assertEqual(response.context['overdue_plans'], 1)

    def test_historical_day_does_not_make_an_expired_goal_look_upcoming(self):
        today=timezone.localdate()
        past=today-timedelta(days=8)
        StudyPlan.objects.create(user=self.user,name='Prazo já vencido',objective='Antigo',
            start_date=past-timedelta(days=1),deadline=today-timedelta(days=1))
        response=self.client.get('/agenda/',{'date':past})
        self.assertEqual(response.context['next_plan'],self.plan)
        self.assertEqual(response.context['days_left'],(self.plan.deadline-today).days)
        self.assertEqual(response.context['overdue_plans'],1)

    def test_midnight_duration_is_split_without_inventing_actual_time(self):
        self.event(start=self.start-timedelta(hours=10), end=self.start-timedelta(hours=8))
        response = self.client.get('/agenda/', {'date': self.day})
        self.assertEqual(response.context['stats']['planned'], 60)
        self.assertIsNone(response.context['stats']['actual'])

    def test_month_markers_are_derived_filtered_and_owned(self):
        count = Event.objects.count()
        args = {'start': self.start.isoformat(), 'end': (self.start+timedelta(days=14)).isoformat(),
            'compact_month': '1', 'scope': 'tasks', 'markers': '1'}
        rows = self.client.get('/agenda/eventos/', args).json()
        self.assertEqual(Event.objects.count(), count)
        self.assertTrue(any(row['id'] == f'goal-{self.goal.pk}' and row['allDay'] for row in rows))
        self.assertFalse(any(row['id'] == f'task-{self.task.pk}' for row in rows))
        other = User.objects.create_user('redesign-other', 'redesign-other@example.invalid')
        self.client.force_login(other)
        self.assertEqual(self.client.get('/agenda/eventos/', args).json(), [])

    def test_commitments_group_series_and_preserve_filtered_pagination(self):
        series = save_series(RoutineCommitment(user=self.user, title='Trabalho', kind='work',
            weekdays=list(range(7)), start_time=time(7), end_time=time(8),
            start_date=self.day, end_date=self.day+timedelta(days=30)))
        response = self.client.get('/agenda/', {'view': 'commitments', 'date': self.day, 'q': 'Trabalho'})
        self.assertEqual(response.context['page'].paginator.count, 1)
        self.assertContains(response, 'Toda a série')
        self.assertContains(response, '<table', html=False)

    def test_duplicate_is_editable_and_has_no_execution_or_plan_links(self):
        event = self.event(study_task=self.task, status='done', actual_minutes=50)
        response = self.client.get('/agenda/eventos/novo/', {'copy': event.pk})
        form = response.context['form']
        self.assertEqual(form.initial['title'], event.title)
        self.assertFalse(form.initial.get('study_task'))
        self.assertFalse(form.instance.pk)
        self.assertIsNone(form.instance.actual_minutes)
        self.assertEqual(form.instance.status, 'planned')
        self.assertEqual(Event.objects.count(), 1)

    def test_duration_resize_enabled_only_for_supported_events(self):
        movable = self.event()
        fixed = self.event(title='Planejador', source='planner')
        rows = self.client.get('/agenda/eventos/', {'start': self.start.isoformat(),
            'end': (self.start+timedelta(days=1)).isoformat()}).json()
        indexed = {row['id']: row for row in rows}
        self.assertTrue(indexed[str(movable.pk)]['durationEditable'])
        self.assertFalse(indexed[str(fixed.pk)]['durationEditable'])

    def test_pagination_keeps_all_search_filters_and_does_not_truncate_query(self):
        for index in range(27):self.event(title=f'Sessão procurada {index}',start=self.start+timedelta(days=index),end=self.start+timedelta(days=index,hours=1))
        args={'view':'commitments','q':'procurada','category':'study','status':'planned','recurrence':'single',
            'from':self.day.isoformat(),'until':(self.day+timedelta(days=30)).isoformat(),'page':'2'}
        response=self.client.get('/agenda/',args)
        self.assertEqual(response.context['page'].paginator.count,27)
        self.assertEqual(len(response.context['page']),2)
        for value in ('q=procurada','category=study','status=planned','recurrence=single'):
            self.assertContains(response,value)

    def test_new_duplicate_queries_enforce_ownership_and_valid_ids(self):
        event=self.event()
        other=User.objects.create_user('copy-other','copy-other@example.invalid')
        self.client.force_login(other)
        for value in (event.pk,'invalid'):
            self.assertEqual(self.client.get('/agenda/eventos/novo/',{'copy':value}).status_code,404)
            self.assertEqual(self.client.get('/contas/perfil/rotina/nova/',{'copy':value}).status_code,404)

    def test_deadline_marker_limit_is_reported_and_filters_cover_full_query(self):
        Event.objects.bulk_create([Event(user=self.user,title=f'Busy {i}',category='personal',start=self.start,end=self.start+timedelta(minutes=30)) for i in range(1001)])
        event=self.event(title='Prova além do limite',category='exam',start=self.start+timedelta(hours=5),end=self.start+timedelta(hours=6))
        args={'start':self.start.isoformat(),'end':(self.start+timedelta(days=1)).isoformat()}
        response=self.client.get('/agenda/eventos/',args)
        self.assertEqual(len(response.json()),1000)
        self.assertEqual(response['X-Results-Truncated'],'1')
        response=self.client.get('/agenda/eventos/',{**args,'scope':'assessments'})
        self.assertEqual([row['id'] for row in response.json()],[str(event.pk)])
        self.assertNotIn('X-Results-Truncated',response)

    def test_calendar_actions_remain_visible_to_agent_context_and_evolution(self):
        from apps.assistant.models import Conversation
        from apps.assistant.user_context import snapshot
        from apps.calendar_app.execution import set_status
        from apps.calendar_app.learning import start_activity
        from apps.accounts.evolution import metrics
        event=self.event(study_task=self.task)
        start_activity(self.user,event.pk)
        set_status(self.user,event.pk,'partial',25,'Rever fatoração')
        observed=metrics(self.user)
        self.assertEqual(observed['reported_minutes'],25)
        self.assertEqual(observed['done_sessions'],0)
        context=snapshot(self.user,Conversation.objects.create(user=self.user),'planning')
        self.assertEqual(context['events'][0]['id'],event.pk)
        self.assertEqual(context['tasks'][0]['daily_goal__date'],self.day)
        self.assertEqual(context['learning']['observed_behavior']['time_observations'],1)
