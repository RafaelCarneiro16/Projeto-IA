"""Fresh, purpose-scoped PostgreSQL snapshots. No cross-user/process cache."""
from datetime import timedelta
from django.utils import timezone
from apps.accounts.models import StudentProfile
from apps.academics.models import Subject, Semester
from apps.calendar_app.models import Event, RoutineCommitment
from apps.planner.models import AvailabilityWindow
from apps.study_plans.models import StudyTask


def snapshot(user, conversation, purpose='all'):
    planning = purpose in ('all', 'planning')
    calendar = purpose in ('all', 'planning', 'calendar')
    profile = StudentProfile.objects.filter(user=user).first() if planning or calendar else None
    facts = {k: v for k, v in conversation.context.items() if k in (
        'objective', 'deadline', 'start_date', 'topics', 'availability', 'effort_minutes', 'planning_mode', 'semester_id', '_pending_fields', '_dialogue','_extra_operations')}
    facts = dict(facts)
    if 'topics' in facts:
        facts['topics'] = [{**{k: v for k, v in t.items() if k in ('name', 'content_type', 'prerequisites')},
            **{k: t.get(k) if k in t.get('provided_fields', []) else None for k in ('prior', 'difficulty', 'exercises')}} for t in facts['topics']]
    windows = [{'weekday': w.weekday, 'start': w.start_time.isoformat(), 'end': w.end_time.isoformat()} for w in AvailabilityWindow.objects.filter(user=user)] if planning or calendar else []
    events = list(Event.objects.filter(user=user, end__gt=timezone.now(),
        start__lt=timezone.now()+timedelta(days=180)).order_by('start').values(
        'id', 'title', 'start', 'end', 'category', 'source', 'routine_series_id', 'updated_at')[:50]) if calendar else []
    for event in events:
        event['start'] = timezone.localtime(event['start']).isoformat()
        event['end'] = timezone.localtime(event['end']).isoformat()
    series = list(RoutineCommitment.objects.filter(user=user, active=True,
        end_date__gte=timezone.localdate()).values('id', 'title', 'kind', 'weekdays',
        'start_time', 'end_time', 'start_date', 'end_date', 'updated_at')[:30]) if calendar else []
    learning={}
    knowledge=conversation.context.get('_material_knowledge',{})
    material_context={'analysis_available':bool(knowledge),'documents':knowledge.get('documents',[])[:8],
        'scope_confirmed':bool(conversation.context.get('_scope_confirmed')),
        'concepts':[{key:concept.get(key) for key in ('name','description','prerequisites','skills','nature','uncertainty','sources')} for concept in knowledge.get('concepts',[])[:8]],
        'questions':knowledge.get('questions',[])[:8],'warnings':knowledge.get('warnings',[])[:5]}
    if planning:
        from apps.calendar_app.models import ClassReflection,ReviewRecommendation,ReviewAttempt
        from apps.accounts.evolution import metrics
        observed=metrics(user,include_effort=False)
        learning={'post_class':list(ClassReflection.objects.filter(user=user).order_by('-created_at').values(
            'content','difficulty','comprehension','importance','event__title')[:8]),
            'pending_reviews':list(ReviewRecommendation.objects.filter(user=user,status='pending').values('id','topic','suggested_date')[:6]),
            'reported_practice':list(ReviewAttempt.objects.filter(user=user).order_by('-created_at').values('retrieval','explanation','application','correct','attempted')[:6]),
            'observed_behavior':{key:observed[key] for key in ('days','demand_count','urgency_observations','emergency_count',
                'start_observations','average_start_lead_days','known_early_observations','late_known_count',
                'late_known_pattern_available','postponements','time_observations','completion_trend')},
            'provenance':'self_report_and_recorded_actions','limitation':'Percepção não comprova domínio; acertos são informados, não verificados automaticamente. Pouca antecedência ou queda de conclusão não identificam a causa nem diagnosticam procrastinação.'}
    return {'version': 'context-v1', 'as_of': timezone.now().isoformat(),
        'conversation': facts,
        'goal': {'value': profile.study_goal if profile and profile.study_goal else None, 'provenance': 'declared' if profile and profile.study_goal else 'unknown'},
        'availability': {'value': facts.get('availability', windows), 'provenance': 'declared',
            'rule': 'Horários sem compromisso não significam disponibilidade.'},
        'subjects': list(Subject.objects.filter(user=user).values('id', 'name', 'difficulty')[:30]) if planning else [],
        'semesters': list(Semester.objects.filter(user=user, end_date__gte=timezone.localdate()).values('id','name','start_date','end_date')[:8]) if planning else [],
        'events': events, 'routine': series,
        'tasks':list(StudyTask.objects.filter(user=user,plan__status='active').values('id','title','due_date','completed','plan_id','daily_goal__date')[:30]) if calendar else [],
        'constraints': profile.routine_context if profile else '',
        'preferences': {'value': profile.habits if planning and profile else {}, 'provenance': 'declared'},
        'purpose': purpose,
        'learning':learning,
        'material_context':material_context,
        'limits': {'events': 50, 'routine': 30, 'subjects': 30}}


def profile_notice(user, conversation):
    if conversation.context.get('_profile_notice_shown'):
        return None
    from apps.accounts.profile_data import profile_progress
    relevant = {'routine', 'goals', 'academic', 'learning', 'behavior'}
    pending = [s for s in profile_progress(user)['steps'] if s['key'] in relevant and s['done'] < s['total']]
    if not pending:
        return None
    conversation.context = {**conversation.context, '_profile_notice_shown': True}
    conversation.save(update_fields=['context', 'updated_at'])
    return {'title': 'Posso personalizar melhor suas recomendações conhecendo um pouco mais sobre você.',
        'steps': [{'title': s['title'], 'estimate': s['estimate'], 'url': s['url']} for s in pending],
        'estimate_basis': 'Estimativas configuradas do produto; ainda sem medição de tempo de preenchimento.'}
