from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Event


@never_cache
@require_safe
def index(request):
    if request.user.is_authenticated:
        from .agenda import index as agenda_index
        return agenda_index(request)
    upcoming = []
    if request.user.is_authenticated:
        upcoming = Event.objects.filter(user=request.user, end__gte=timezone.now()).select_related("subject")[:6]
    return render(request, "calendar/index.html", {"upcoming": upcoming})


@never_cache
@login_required
@require_safe
def events(request):
    try:
        start = parse_datetime(request.GET.get("start", ""))
        end = parse_datetime(request.GET.get("end", ""))
        if not start or not end:
            raise ValueError
        if timezone.is_naive(start): start = timezone.make_aware(start)
        if timezone.is_naive(end): end = timezone.make_aware(end)
        if not timedelta(0) < end - start <= timedelta(days=370): raise ValueError
    except (ValueError, TypeError, OverflowError):
        return JsonResponse({"detail": "Informe um intervalo válido de até 370 dias."}, status=400)
    records=Event.objects.filter(user=request.user,start__lt=end,end__gt=start).select_related('routine_series')
    scope=request.GET.get('scope','')
    if scope in ('relevant','assessments'):
        from django.db.models import Q
        selected=Q(category__in=['exam','assignment'])
        if scope=='relevant':selected|=Q(review_recommendation__isnull=False)
        records=records.filter(selected)
    elif scope=='reviews':records=records.filter(review_recommendation__isnull=False)
    elif scope=='tasks':records=records.none()
    elif scope=='routine':records=records.filter(routine_series__isnull=False)
    elif request.GET.get('compact_month')=='1' and scope!='all':records=records.filter(routine_series__isnull=True)
    data=[{
        "id": str(event.pk), "title": event.title, "start": event.start.isoformat(),
        "end": event.end.isoformat(), "allDay": event.all_day,
        "url": reverse("calendar_app:detail", args=[event.pk]),
        'editable':event.flexible and not event.routine_series_id and event.source!='planner' and event.status!='done',
        'durationEditable':event.flexible and not event.routine_series_id and event.source!='planner' and event.status!='done',
        "classNames": [f"event-{event.routine_series.kind if event.routine_series_id else event.category}",f'status-{event.status}'],
        "extendedProps": {"category": event.display_category,'version':event.updated_at.isoformat(),'moveUrl':reverse('calendar_app:move',args=[event.pk])},
    } for event in records[:1000]]
    if request.GET.get('markers')=='1':
        from .presentation import deadline_markers
        data.extend(deadline_markers(request.user,start,end,scope or 'all'))
    truncated=records.count()>1000 or len(data)>1000
    data=data[:1000]
    if request.GET.get('availability')=='1' and (end-start).days<=8:
        from .execution import available_intervals
        day=timezone.localdate(start)
        while day<timezone.localdate(end):
            for left,right in available_intervals(request.user,day):data.append({'start':left.isoformat(),'end':right.isoformat(),'display':'background','classNames':['declared-availability']})
            day+=timedelta(days=1)
    response=JsonResponse(data,safe=False)
    if truncated:response['X-Results-Truncated']='1'
    return response
