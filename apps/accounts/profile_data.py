"""Private, bounded contextual access. No automatic LLM submission or predictions."""
from datetime import timedelta
from django.utils import timezone
from django.urls import reverse
from apps.academics.models import Semester,EducationEnrollment
from apps.calendar_app.models import Event, RoutineCommitment, RoutineDraft
from apps.planner.models import AvailabilityWindow, StudyStyleAnswer
from apps.study_plans.models import StudyPlan, StudyTask
from .models import StudentProfile, BehavioralAnswer
from .behavior import ALL_QUESTIONS
from apps.planner.style import QUESTION_BY_ID, validate_answer


def profile_progress(user):
    profile = StudentProfile.objects.filter(user=user).first() or StudentProfile(user=user)
    habits = profile.habits
    habit_keys = ('peak_shift', 'formats', 'environment')
    habit_count = sum(habits.get(k) not in (None, '', []) for k in habit_keys)
    has_routine = RoutineCommitment.objects.filter(user=user, active=True, end_date__gte=timezone.localdate()).exists() or AvailabilityWindow.objects.filter(user=user).exists()
    academic = Semester.objects.filter(user=user).exists() or EducationEnrollment.objects.filter(user=user).exists() or profile.education_level != 'unspecified'
    goals = bool(profile.study_goal.strip()) or StudyPlan.objects.filter(user=user).exists()
    data = [
        ('personal', 'Informações pessoais', 'Como você prefere ser chamado.', 'user', int(bool(user.first_name and user.email)), 1, '1 min'),
        ('behavior', 'Perfil comportamental', 'Conheça suas tendências no cotidiano.', 'sparkles', 0, 28, '7–9 min'),
        ('learning', 'Perfil de aprendizagem', 'Reconheça como organiza e acompanha a aprendizagem.', 'book', 0, 15, '4–5 min'),
        ('routine', 'Minha rotina', 'Conecte compromissos e disponibilidade real.', 'calendar', int(has_routine or bool(profile.routine_reviewed_at)), 1, '3–5 min'),
        ('habits', 'Preferências e hábitos de estudo', 'Conte o que funciona e o que dificulta estudar.', 'book', habit_count, len(habit_keys), '3 min'),
        ('academic', 'Contexto acadêmico', 'Organize seu curso, disciplinas e avaliações.', 'book', int(academic), 1, '2 min'),
        ('goals', 'Meus objetivos', 'Dê uma direção aos seus próximos passos.', 'target', int(goals), 1, '1 min'),
    ]
    from .questionnaires import SETS,saved_answers
    data=[(k,t,b,i,len(saved_answers(user,k)) if k in SETS else d,len(SETS[k]) if k in SETS else n,e) for k,t,b,i,d,n,e in data]
    steps = []
    for key, title, benefit, icon, done, total, estimate in data:
        done = min(done, total)
        steps.append(dict(key=key, title=title, benefit=benefit, icon=icon, done=done, total=total, estimate=estimate,
                          state='Concluído' if done == total else 'Em andamento' if done else 'Pendente',
                          url=reverse('accounts:profile_section', args=[key])))
    if RoutineDraft.objects.filter(user=user, status__in=['draft', 'interpreting']).exists():
        for step in steps:
            if step['key'] == 'routine' and step['done'] == 0:
                step['state'] = 'Em andamento'
    progress = round(sum(s['done'] / s['total'] for s in steps) / len(steps) * 100)
    return {'steps': steps, 'progress': progress, 'complete': all(s['done'] == s['total'] for s in steps),
            'dismissed': bool(profile.setup_dismissed_until and profile.setup_dismissed_until > timezone.now())}


def daily_summary(user):
    from apps.calendar_app.agenda import context
    today = timezone.localdate()
    events = Event.objects.filter(user=user)
    daily = events.filter(start__date=today)
    studies = daily.filter(category='study')
    execution=context(user,today)
    return {'execution':execution['stats'],'today': list(daily.select_related('subject')[:8]),
            'next_events': list(events.filter(start__gt=timezone.now()).order_by('start')[:4]),
            'assessments': list(events.filter(start__gte=timezone.now(), category__in=['exam', 'assignment'])[:3]),
            'study_minutes': sum(int((e.end-e.start).total_seconds()/60) for e in studies),
            'done': studies.filter(status='done').count(), 'study_count': studies.count(),
            'plans': list(StudyPlan.objects.filter(user=user, status='active').prefetch_related('tasks')[:3]),
            'next_tasks': list(StudyTask.objects.filter(user=user, completed=False).select_related('plan').order_by('due_date')[:4])}


def personalization_context(user, section):
    """Explicit allowlist: caller chooses a section, never receives the whole history."""
    p = StudentProfile.objects.filter(user=user).first()
    if section == 'habits':
        return {'provenance': 'declared', 'data': p.habits if p else {}}
    if section == 'behavior':
        from .questionnaires import report
        return report(user,'behavior')
    if section == 'learning':
        from .questionnaires import report
        return report(user,'learning')
    if section == 'goals':
        return {'provenance': 'declared', 'goal': p.study_goal if p else '', 'plans': list(StudyPlan.objects.filter(user=user, status='active').values('id', 'name', 'deadline')[:10])}
    if section == 'routine':
        return {'provenance': 'confirmed', 'data': list(RoutineCommitment.objects.filter(user=user, active=True).values('title', 'weekdays', 'start_time', 'end_time', 'start_date', 'end_date')[:40]),
                'availability': list(AvailabilityWindow.objects.filter(user=user).values('weekday', 'start_time', 'end_time')[:40]),
                'declared_constraints': p.routine_context if p else ''}
    if section == 'execution':
        from django.db.models import Q,Sum
        from apps.calendar_app.models import ExecutionRecord,ReplanningRequest
        from django.db.models.functions import ExtractHour
        recent = Event.objects.filter(user=user, start__gte=timezone.now()-timedelta(days=30), start__lte=timezone.now()).filter(Q(category__in=['study','task'])|Q(executable=True))
        return {'provenance': 'recorded_status', 'planned': recent.count(), 'done': recent.filter(status='done').count(), 'missed': recent.filter(status='missed').count(),
                'partial':recent.filter(status='partial').count(),'deferred':recent.filter(status='deferred').count(),
                'actual_minutes':recent.aggregate(total=Sum('actual_minutes'))['total'],'reported_sessions':recent.filter(actual_minutes__isnull=False).count(),
                'execution_records':ExecutionRecord.objects.filter(user=user,created_at__gte=timezone.now()-timedelta(days=30)).count(),
                'replanning_requests':ReplanningRequest.objects.filter(user=user,created_at__gte=timezone.now()-timedelta(days=30)).count(),'inferences': []}
    raise ValueError('Unknown profile section')
