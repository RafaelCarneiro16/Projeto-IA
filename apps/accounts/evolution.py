"""Reproducible observations, not diagnoses or predictions. Unknown stays unknown."""
from collections import Counter
from datetime import date,datetime,timedelta
from statistics import mean
from django.db.models import Q
from django.utils import timezone
from apps.assistant.models import LearningDemand
from apps.calendar_app.models import Event,ExecutionRecord,ClassReflection,ReviewRecommendation,ReviewAttempt


def recorded_starts(user,demands):
    identities={str(d.pk):d.pk for d in demands}
    result={d.pk:[] for d in demands}
    records=ExecutionRecord.objects.filter(user=user,action='start').filter(
        Q(task__plan__demand_id__in=list(result))|Q(after__demand_id__in=list(identities))).select_related('task__plan')
    for record in records:
        identity=(record.task.plan.demand_id if record.task_id else None) or identities.get(record.after.get('demand_id'))
        if identity not in result:continue
        try:
            started=datetime.fromisoformat(record.after['started_at'])
            if timezone.is_naive(started):continue
        except (KeyError,ValueError,TypeError):continue
        result[identity].append((started,record.after.get('demand_deadline')))
    return result


def completion_trend(user):
    """Compare recorded outcomes in adjacent seven-day windows; unknown is excluded."""
    now=timezone.now();middle=now-timedelta(days=7)
    rows=Event.objects.filter(user=user,start__gte=now-timedelta(days=14),end__lt=now).filter(
        Q(category='study')|Q(study_task__isnull=False)|Q(executable=True)).values_list('start','status')
    windows=[{'recorded':0,'done':0,'unknown':0} for _ in range(2)]
    for start,status in rows:
        bucket=windows[1 if start>=middle else 0]
        if status in ('done','partial','missed','deferred'):
            bucket['recorded']+=1;bucket['done']+=status=='done'
        else:bucket['unknown']+=1
    enough=all(window['recorded']>=3 for window in windows)
    previous,recent=windows
    return {'previous':previous,'recent':recent,'enough':enough,
        'decline':enough and recent['done']*previous['recorded']<previous['done']*recent['recorded'],
        'criterion':'Atividades agendadas em duas janelas consecutivas de sete dias, com pelo menos três resultados informados em cada. Não é teste estatístico nem diagnóstico.'}


def metrics(user,days=90,*,include_effort=True):
    now=timezone.now();cutoff=now-timedelta(days=days)
    demand_query=LearningDemand.objects.filter(user=user,status__in=['active','completed'],registered_at__gte=cutoff).order_by('registered_at')
    if include_effort:demand_query=demand_query.prefetch_related('proposals','plans__tasks')
    demands=list(demand_query)
    linked_events=list(Event.objects.filter(user=user,study_task__plan__demand_id__in=[d.pk for d in demands]).select_related('study_task__plan'))
    grouped={d.pk:[] for d in demands}
    for event in linked_events:grouped[event.study_task.plan.demand_id].append(event)
    start_records=recorded_starts(user,demands)
    urgency_known=[d for d in demands if d.initial_urgency in ('emergency','constrained','planned','feasible')]
    emergencies=[d for d in urgency_known if d.initial_urgency in ('emergency','constrained')]
    starts=[];late_known=[];known_early=[];details=[];effort_pairs=[]
    for demand in demands:
        events_for_demand=grouped[demand.pk]
        candidates=start_records[demand.pk]+[(e.actual_started_at,None) for e in events_for_demand if e.actual_started_at]
        started,deadline_at_start=min(candidates,key=lambda pair:pair[0]) if candidates else (None,None)
        if started:
            try:end=date.fromisoformat(deadline_at_start) if deadline_at_start else demand.initial_deadline
            except (ValueError,TypeError):end=demand.initial_deadline
            lead=(end-timezone.localdate(started)).days;starts.append(lead)
            if demand.known_on and (end-demand.known_on).days>=7:
                known_early.append(demand)
                if lead<=2:late_known.append(demand)
        else:lead=None
        details.append({'demand':demand,'lead_days':lead,'started_at':started})
        if not include_effort:continue
        proposals=[p for p in demand.proposals.all() if p.confirmed_at]
        first=min(proposals,key=lambda p:p.created_at,default=None)
        last=max(proposals,key=lambda p:p.created_at,default=None)
        observed=[e for e in events_for_demand if e.category=='study']
        latest_plan=max(demand.plans.all(),key=lambda p:p.created_at,default=None)
        same_scope=bool(first and last) and {t['name'] for t in first.data.get('facts',{}).get('topics',[])}=={t['name'] for t in last.data.get('facts',{}).get('topics',[])}
        if same_scope and observed and all(e.status=='done' and e.actual_minutes is not None for e in observed) and latest_plan and all(t.completed for t in latest_plan.tasks.all()) and first.data.get('estimated_minutes'):
            effort_pairs.append({'demand':demand.pk,'estimated':first.data['estimated_minutes'],'reported':sum(e.actual_minutes for e in observed)})
    events=list(Event.objects.filter(user=user).filter(Q(start__gte=cutoff,start__lte=now)|Q(actual_started_at__gte=cutoff,actual_started_at__lte=now)).filter(Q(category__in=['study','task'])|Q(executable=True)))
    paired=[e for e in events if e.actual_minutes is not None]
    known_status=[e for e in events if e.status in ('done','partial','missed','deferred')]
    done=[e for e in events if e.status=='done']
    postponements=0
    for record in ExecutionRecord.objects.filter(user=user,created_at__gte=cutoff,action__in=['reschedule','execution']):
        if record.action=='execution' and record.after.get('status')=='deferred' and record.before.get('status')!='deferred':postponements+=1
        elif record.action=='reschedule' and record.before.get('start') and record.after.get('start'):
            try:postponements+=datetime.fromisoformat(record.after['start'])>datetime.fromisoformat(record.before['start'])
            except ValueError:pass
    monthly=Counter(timezone.localdate(d.registered_at).strftime('%Y-%m') for d in demands)
    monthly_emergency=Counter(timezone.localdate(d.registered_at).strftime('%Y-%m') for d in emergencies)
    monthly_known=Counter(timezone.localdate(d.registered_at).strftime('%Y-%m') for d in urgency_known)
    maximum=max(monthly.values(),default=1)
    trend=[{'month':month,'demands':count,'emergency':monthly_emergency[month],'unknown':count-monthly_known[month],'width':round(count/maximum*100)} for month,count in sorted(monthly.items())]
    actual=sum(e.actual_minutes for e in paired) if paired else None
    paired_planned=sum(e.planned_minutes for e in paired) if paired else None
    start_dates={timezone.localdate(value) for value in Event.objects.filter(user=user,actual_started_at__gte=cutoff).values_list('actual_started_at',flat=True)}
    for record in ExecutionRecord.objects.filter(user=user,action='start',created_at__gte=cutoff):
        try:
            value=datetime.fromisoformat(record.after['started_at'])
            if timezone.is_aware(value) and cutoff<=value<=now:start_dates.add(timezone.localdate(value))
        except (KeyError,ValueError,TypeError):pass
    start_days=len(start_dates)
    return {'version':'behavior-observations-v1','days':days,'completion_trend':completion_trend(user),'demand_count':len(demands),'urgency_observations':len(urgency_known),
        'emergency_count':len(emergencies),'emergency_rate':round(100*len(emergencies)/len(urgency_known),1) if urgency_known else None,
        'start_observations':len(starts),'average_start_lead_days':round(mean(starts),1) if starts else None,
        'last_minute_starts':sum(v<=2 for v in starts),'known_early_observations':len(known_early),'late_known_count':len(late_known),
        'late_known_pattern_available':len(known_early)>=3,'postponements':postponements,'planned_sessions':len(events),'done_sessions':len(done),
        'known_status_sessions':len(known_status),'unknown_status_sessions':len(events)-len(known_status),
        'completion_rate_recorded':round(100*len(done)/len(known_status),1) if known_status else None,
        'reported_minutes':actual,'paired_planned_minutes':paired_planned,'time_observations':len(paired),
        'time_ratio':round(actual/paired_planned,2) if paired_planned else None,'days_with_start_record':start_days,
        'completed_reviews':ReviewAttempt.objects.filter(user=user,created_at__gte=cutoff).count(),
        'pending_reviews':ReviewRecommendation.objects.filter(user=user,status='pending').count(),
        'trend':trend,'demands':details,
        'effort_observations':len(effort_pairs),'completed_demand_effort':effort_pairs,
        'mean_effort_error_minutes':round(mean(abs(p['reported']-p['estimated']) for p in effort_pairs),1) if effort_pairs else None,
        'limitations':['Urgência não equivale a procrastinação.','Início é o horário em que você acionou Registrar início; não é inferido do horário planejado.',
            'Tempo realizado e resultados dependem dos seus registros.','Dias sem registro e horários não informados permanecem desconhecidos.',
            'Início próximo do prazo em demanda conhecida antes é um padrão descritivo; não identifica sua causa nem constitui diagnóstico.']}


def insights(user,observations=None):
    now=timezone.now();result=[]
    for reflection in ClassReflection.objects.filter(user=user,comprehension__lte=2,event__end__gte=now-timedelta(days=30)).select_related('event')[:3]:
        result.append({'title':'Retomar '+(reflection.content or reflection.event.title)[:120],
            'text':'Você relatou dúvidas após esta aula. Uma revisão ou exercício pode ajudar a localizar as lacunas; esse relato não mede domínio.',
            'url':f'/agenda/eventos/{reflection.event_id}/','source':'declared_comprehension'})
    overdue=Event.objects.filter(user=user,end__lt=now,start__gte=now-timedelta(days=14),status__in=['deferred','missed']).filter(Q(category='study')|Q(executable=True)).count()
    if overdue:result.append({'title':'Rever atividades pendentes','text':f'{overdue} atividades têm adiamento ou não realização registrados. Revise prioridades e capacidade antes de mover os horários.','url':'/agenda/?view=commitments&status=deferred','source':'recorded_execution'})
    upcoming=Event.objects.filter(user=user,start__gt=now,start__lte=now+timedelta(days=21),category__in=['exam','assignment']).order_by('start').first()
    if upcoming:
        text='Há um prazo nas próximas semanas. Você pode distribuir a preparação dentro da disponibilidade confirmada.'
        if observations and observations['late_known_pattern_available'] and observations['late_known_count']:
            text+=f" Em {observations['known_early_observations']} demandas conhecidas com antecedência, {observations['late_known_count']} tiveram início registrado nos dois últimos dias. Uma preparação distribuída pode ajudar a evitar acúmulo; esses registros não explicam os motivos dos atrasos."
        result.append({'title':'Preparar '+upcoming.title,'text':text,'url':'/assistente/','source':'registered_deadline'})
    return result[:4]
