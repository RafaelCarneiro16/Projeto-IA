from datetime import datetime,timedelta
from django.core.paginator import Paginator
from django.db.models import Q, Min
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.shortcuts import render
from apps.study_plans.models import StudyTask,StudyPlan
from apps.accounts.models import StudentProfile
from .models import Event,RoutineCommitment

VIEWS=[('day','Meu dia','home'),('week','Minha semana','calendar'),('month','Calendário mensal','calendar'),('commitments','Compromissos','book'),('routine','Minha rotina','calendar')]

def selected_day(raw):
    try:
        day=parse_date(raw or '') or timezone.localdate()
        return day if 1<day.year<9999 else timezone.localdate()
    except (ValueError,TypeError):return timezone.localdate()

def context(user,day):
    from apps.study_plans.models import DailyGoal
    start=timezone.make_aware(datetime.combine(day,datetime.min.time()));end=start+timedelta(days=1)
    events=Event.objects.filter(user=user,start__lt=end,end__gt=start).select_related('subject','routine_series','study_task__plan','review_recommendation').prefetch_related('checklist')
    rows=list(events);executable=[e for e in rows if e.can_execute]
    started=[e for e in executable if timezone.localdate(e.start)==day]
    minutes=[e.actual_minutes for e in started if e.actual_minutes is not None]
    for event in rows:
        event.is_late=event.end<timezone.now() and event.can_execute and event.status not in ('done','missed')
        event.day_minutes=int((min(event.end,end)-max(event.start,start)).total_seconds()/60)
        event.agenda_label='Revisão' if getattr(event,'review_recommendation',None) else event.display_category
        event.agenda_kind='review' if getattr(event,'review_recommendation',None) else event.routine_series.kind if event.routine_series_id else event.category
        event.agenda_icon={'review':'history','study':'book','task':'check','exam':'target','assignment':'target','work':'tools','sleep':'moon','rest':'sun','break':'sun'}.get(event.agenda_kind,'calendar')
    plans=StudyPlan.objects.filter(user=user,status='active').prefetch_related('tasks')
    reference=max(day,timezone.localdate())
    plan=plans.filter(deadline__gte=reference).order_by('deadline').first()
    from .models import ReviewRecommendation
    return {'activities':rows,'daily_goals':DailyGoal.objects.filter(user=user,date=day,task__scheduled_event__isnull=True).filter(Q(task__plan__status='active')|Q(task__completed=True)).select_related('task__plan'),'review_proposals':ReviewRecommendation.objects.filter(user=user,status='pending').order_by('suggested_date')[:5],
        'unscheduled':StudyTask.objects.filter(user=user,plan__status='active',completed=False,scheduled_event__isnull=True,due_date__lte=day).filter(Q(daily_goal__isnull=True)|Q(daily_goal__date__lt=day)).select_related('plan')[:20],
        'stats':{'planned':sum(int((min(e.end,end)-max(e.start,start)).total_seconds()/60) for e in executable),'actual':sum(minutes) if minutes else None,
                 'completed_planned_minutes':sum(int((min(e.end,end)-max(e.start,start)).total_seconds()/60) for e in executable if e.status=='done'),
                 'remaining_planned_minutes':sum(int((min(e.end,end)-max(e.start,start)).total_seconds()/60) for e in executable if e.status!='done'),
                 'done':sum(e.status=='done' for e in executable),'remaining':sum(e.status!='done' for e in executable),'total':len(executable),'unknown':sum(e.actual_minutes is None for e in started)},
        'next_plan':plan,'days_left':(plan.deadline-reference).days if plan else None,
        'overdue_plans':plans.filter(deadline__lt=reference).count(),'reference_is_future':day>timezone.localdate(),
        'plan_total':len(plan.tasks.all()) if plan else 0,
        'plan_done':sum(t.completed for t in plan.tasks.all()) if plan else 0}

def index(request,extra=None):
    day=selected_day(request.GET.get('date'));view=request.GET.get('view','day')
    if view not in dict((k,t) for k,t,_ in VIEWS):view='day'
    ctx={'day':day,'agenda_view':view,'agenda_navigation':VIEWS,'previous_day':day-timedelta(days=1),'next_day':day+timedelta(days=1),'today':timezone.localdate(),'filters':[('all','Tudo'),('study','Estudos'),('commitments','Compromissos'),('pending','Pendentes'),('done','Concluídos')]}
    ctx.update(context(request.user,day))
    mode=request.GET.get('filter','all');ctx['filter']=mode
    if mode=='study':ctx['activities']=[e for e in ctx['activities'] if e.category=='study']
    elif mode=='commitments':ctx['activities']=[e for e in ctx['activities'] if not e.can_execute]
    elif mode=='pending':ctx['activities']=[e for e in ctx['activities'] if e.can_execute and e.status!='done']
    elif mode=='done':ctx['activities']=[e for e in ctx['activities'] if e.status=='done']
    if mode=='commitments':ctx['daily_goals']=ctx['daily_goals'].none();ctx['unscheduled']=[]
    elif mode=='pending':ctx['daily_goals']=ctx['daily_goals'].filter(task__completed=False)
    elif mode=='done':ctx['daily_goals']=ctx['daily_goals'].filter(task__completed=True);ctx['unscheduled']=[]
    ctx['calendar_scope']=request.GET.get('scope','relevant') if request.GET.get('scope','relevant') in ('relevant','assessments','reviews','tasks','routine','all') else 'relevant'
    if view=='commitments':
        records=Event.objects.filter(user=request.user).select_related('subject','routine_series')
        query=request.GET.get('q','')[:120];category=request.GET.get('category','');status=request.GET.get('status','');recurrence=request.GET.get('recurrence','')
        left=selected_day(request.GET.get('from')) if request.GET.get('from') else day
        right=selected_day(request.GET.get('until')) if request.GET.get('until') else left+timedelta(days=90)
        if right<left or (right-left).days>366:right=left+timedelta(days=90)
        records=records.filter(start__date__gte=left,start__date__lte=right)
        if query:records=records.filter(Q(title__icontains=query)|Q(description__icontains=query))
        if category in dict(Event.Category.choices):records=records.filter(category=category)
        elif category.startswith('routine:') and category[8:] in dict(RoutineCommitment.KINDS):records=records.filter(routine_series__kind=category[8:])
        if status in dict(Event.Status.choices):records=records.filter(status=status)
        if recurrence=='recurring':records=records.filter(routine_series__isnull=False)
        elif recurrence=='single':records=records.filter(routine_series__isnull=True)
        # One representative per ordinary series; overrides remain individual occurrences.
        firsts=records.filter(routine_series__isnull=False,routine_override=False).order_by().values('routine_series_id').annotate(first=Min('pk')).values('first')
        records=records.filter(Q(routine_series__isnull=True)|Q(routine_override=True)|Q(pk__in=firsts)).order_by('start','pk')
        categories=list(Event.Category.choices)+[(f'routine:{key}',label+' (rotina)') for key,label in RoutineCommitment.KINDS]
        ctx.update(page=Paginator(records,25).get_page(request.GET.get('page')),query=query,categories=categories,statuses=Event.Status.choices,category=category,status=status,recurrence=recurrence,from_date=left,until_date=right)
    if view=='routine':
        ctx['commitments']=list(RoutineCommitment.objects.filter(user=request.user,active=True,end_date__gte=timezone.localdate()))
        ctx['routine_week']=[{'title':title,'items':[c for c in ctx['commitments'] if number in c.weekdays]} for number,title in enumerate(['Segunda','Terça','Quarta','Quinta','Sexta','Sábado','Domingo'])]
        from .presentation import routine_grid
        ctx['routine_events']=routine_grid(ctx['commitments'])
        from apps.planner.models import AvailabilityWindow
        ctx['availability']=AvailabilityWindow.objects.filter(user=request.user)
        from .routine_forms import RoutineDescriptionForm
        from apps.planner.forms import AvailabilityFormSet
        profile=StudentProfile.objects.filter(user=request.user).first()
        ctx['description_form']=RoutineDescriptionForm(initial={'description':profile.routine_description if profile else '',
            'retain':bool(profile and profile.routine_description),'constraints':profile.routine_context if profile else ''})
        ctx['availability_formset']=AvailabilityFormSet(queryset=AvailabilityWindow.objects.filter(user=request.user),form_kwargs={'user':request.user})
        ctx['availability_formset'].extra=1
    if extra:ctx.update(extra)
    return render(request,'calendar/agenda.html',ctx)
