"""Opt-in preparation for future research. No training, prediction, file or network IO."""
from django.utils import timezone
from apps.accounts.models import StudentProfile
from apps.assistant.models import LearningDemand
from apps.calendar_app.models import Event

SCHEMA_VERSION='learning-observations-v1'


def research_rows(user):
    # Check consent afresh so revocation takes effect on the next extraction.
    if not StudentProfile.objects.filter(user_id=user.pk,user__is_active=True,data_consent=True,data_consent_at__isnull=False).exists():return []
    result=[]
    demands=list(LearningDemand.objects.filter(user=user,status__in=['active','completed']).order_by('registered_at'))
    from .evolution import recorded_starts
    starts=recorded_starts(user,demands)
    for index,demand in enumerate(demands):
        events=list(Event.objects.filter(user=user,study_task__plan__demand=demand))
        started=min([timestamp for timestamp,_ in starts[demand.pk]]+[e.actual_started_at for e in events if e.actual_started_at],default=None)
        completed=bool(events) and all(e.status=='done' for e in events)
        known_time=completed and all(e.actual_minutes is not None for e in events)
        features={'registered_to_initial_deadline_days':(demand.initial_deadline-timezone.localdate(demand.registered_at)).days,
            'known_to_deadline_days':(demand.initial_deadline-demand.known_on).days if demand.known_on else None,
            'estimated_minutes':demand.estimated_minutes,'available_minutes':demand.available_minutes,
            'initial_urgency':demand.initial_urgency or None}
        result.append({'schema_version':SCHEMA_VERSION,'row':index,'features':features,
            'missing':{key:value is None for key,value in features.items()},
            'outcomes':{'recorded_start_lead_days':(demand.initial_deadline-timezone.localdate(started)).days if started else None,
                'all_sessions_marked_done':completed if events else None,'reported_minutes':sum(e.actual_minutes for e in events) if known_time else None},
            'limitations':['Início é acionamento registrado, não observação direta de aprendizagem.','Conclusão, minutos e acertos dependem dos registros do usuário.','Outcomes não podem ser usados como features em uma previsão anterior ao início.']})
    return result
