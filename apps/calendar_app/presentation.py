"""Read-only projections for existing calendar records. Never persist display markers."""
from datetime import date, datetime, timedelta
from django.urls import reverse


def routine_grid(series):
    monday=date(2000,1,3)
    result=[]
    for item in series:
        for weekday in item.weekdays:
            start=datetime.combine(monday+timedelta(days=weekday),item.start_time)
            end=datetime.combine(start.date()+timedelta(days=item.end_time<=item.start_time),item.end_time)
            result.append({'id':f'series-{item.pk}-{weekday}', 'title':f'{item.title} · {item.get_kind_display()}',
                'start':start.isoformat(), 'end':end.isoformat(), 'editable':False,
                'url':reverse('accounts:routine_edit',args=[item.pk]), 'classNames':[f'event-{item.kind}']})
            if weekday==6 and end.date()>start.date():
                # Sunday night continues into Monday in the habitual circular week.
                result.append({**result[-1], 'id':f'series-{item.pk}-carry',
                    'start':(start-timedelta(days=7)).isoformat(), 'end':(end-timedelta(days=7)).isoformat()})
    return result


def deadline_markers(user, start, end, scope):
    from apps.study_plans.models import StudyPlan, StudyTask, DailyGoal
    from django.utils import timezone
    left=timezone.localdate(start);right=timezone.localdate(end)
    # End is exclusive. ISO dates are all-day markers, never fabricated sessions.
    result=[]
    def add(key,title,day,url,kind):
        result.append({'id':key,'title':title,'start':day.isoformat(),'allDay':True,
            'editable':False,'durationEditable':False,'url':url,'classNames':[f'event-{kind}','deadline-marker'],
            'extendedProps':{'marker':kind}})
    if scope in ('relevant','tasks','all'):
        plans=StudyPlan.objects.filter(user=user,status='active',deadline__gte=left,deadline__lt=right)
        for plan in plans[:1001]:add(f'plan-{plan.pk}',f'Prazo · {plan.name}',plan.deadline,reverse('study_plans:detail',args=[plan.pk]),'deadline')
        goals=DailyGoal.objects.filter(user=user,date__gte=left,date__lt=right,task__completed=False,
            task__plan__status='active',task__scheduled_event__isnull=True).select_related('task')
        for goal in goals[:1001]:add(f'goal-{goal.pk}',f'Meta · {goal.task.title}',goal.date,reverse('study_plans:detail',args=[goal.task.plan_id]),'goal')
        tasks=StudyTask.objects.filter(user=user,plan__status='active',completed=False,due_date__gte=left,due_date__lt=right,
            scheduled_event__isnull=True,daily_goal__isnull=True)
        for task in tasks[:1001]:add(f'task-{task.pk}',f'Prazo da tarefa · {task.title}',task.due_date,reverse('study_plans:detail',args=[task.plan_id]),'deadline')
    return result
