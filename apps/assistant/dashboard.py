from collections import defaultdict
from datetime import date, datetime, time
from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError
from django.db.models import Avg, Count, Sum, F, Value
from django.db.models.functions import TruncDate, Coalesce
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .limits import charged_cost, charged_tokens
from .models import AgentPolicy, Document, Interaction, LLMCall
from .models import BudgetAlert
from .models import ComponentRun,ScientificArticle,ScientificEvidence,PlanningRule
from .finance import financial_snapshot
from django.conf import settings


def monitoring_context(request):
    policy = AgentPolicy.current()
    interactions = Interaction.objects.all()
    for field, lookup in [('user', 'message__conversation__user_id'), ('conversation', 'message__conversation_id'), ('status', 'status'), ('intent', 'intent')]:
        value = request.GET.get(field)
        if value:
            try:
                interactions = interactions.filter(**{lookup: value})
            except (ValueError, TypeError, ValidationError):
                interactions = interactions.none()
    for key, lookup in [('start', 'created_at__date__gte'), ('end', 'created_at__date__lte')]:
        try:
            if request.GET.get(key):
                interactions = interactions.filter(**{lookup: date.fromisoformat(request.GET[key])})
        except ValueError:
            interactions = interactions.none()
    if request.GET.get('model'):
        interactions = interactions.filter(calls__model=request.GET['model'])
    if request.GET.get('component'):
        interactions = interactions.filter(components__contains=[request.GET['component']])
    try:
        if request.GET.get('min_tokens'):
            interactions = interactions.annotate(known_tokens=Coalesce(Sum(F('calls__input_tokens') + F('calls__output_tokens')), 0)).filter(known_tokens__gte=int(request.GET['min_tokens']))
        if request.GET.get('min_cost'):
            minimum = Decimal(request.GET['min_cost'])
            if not minimum.is_finite():
                raise ValueError()
            interactions = interactions.annotate(known_cost=Sum('calls__cost_usd')).filter(known_cost__gte=minimum)
    except (ValueError, TypeError, ArithmeticError):
        interactions = interactions.none()
    # Start a clean queryset so subsequent grouping does not inherit filter joins
    # or HAVING clauses from per-interaction token/cost aggregates.
    interaction_ids = list(interactions.values_list('pk', flat=True).distinct())
    interactions = Interaction.objects.filter(pk__in=interaction_ids)
    calls = list(LLMCall.objects.filter(interaction__in=interactions).select_related('interaction__message__conversation'))
    totals = {'interactions': interactions.count(), 'calls': len(calls), 'input': sum(c.input_tokens or 0 for c in calls),
        'output': sum(c.output_tokens or 0 for c in calls), 'unknown_calls': sum(c.input_tokens is None or c.output_tokens is None for c in calls),
        'cost': sum((c.cost_usd or Decimal(0) for c in calls), Decimal(0)), 'cost_unknown': sum(c.cost_usd is None for c in calls),
        'blocked': interactions.filter(status='blocked').count(), 'limited': interactions.filter(status='limited').count(),
        'errors': interactions.filter(status__in=['failed', 'unavailable']).count(),
        'local': interactions.filter(calls__isnull=True).count(), 'active_users': interactions.values('message__conversation__user_id').distinct().count(),
        'duration': interactions.aggregate(value=Avg('duration_ms'))['value'] or 0,
        'documents': Document.objects.filter(status__in=['ready', 'partial'], conversation__messages__interaction__in=interactions).distinct().count()}
    totals['tokens'] = totals['input'] + totals['output']
    totals['cached'] = sum(c.cached_tokens or 0 for c in calls)
    totals['cache_unknown'] = sum(c.cached_tokens is None for c in calls)
    totals['average_cost'] = totals['cost'] / max(1, totals['interactions'])
    totals['real_calls']=sum(c.provider=='openai' for c in calls)
    totals['simulated_calls']=sum(c.provider=='mock' for c in calls)
    totals['average'] = round(totals['tokens'] / max(1, totals['interactions']), 1)
    now = timezone.now()
    month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_calls = LLMCall.objects.filter(created_at__gte=month)
    budget = {'tokens': sum(map(charged_tokens, month_calls)), 'limit_tokens': policy.global_monthly_tokens}
    budget['remaining_tokens'] = max(0, budget['limit_tokens']-budget['tokens'])
    finance = financial_snapshot(policy)
    science={'articles':ScientificArticle.objects.count(),'processed':ScientificArticle.objects.filter(status__in=['ready','partial']).count(),
        'approved':ScientificEvidence.objects.filter(approved=True).count(),'pending':ScientificEvidence.objects.filter(review_status='pending').count(),
        'rejected':ScientificEvidence.objects.filter(review_status='rejected').count(),'rules':PlanningRule.objects.filter(active=True).count()}
    financial_alerts = [{'threshold': p, 'amount': finance['credits']*Decimal(p)/100, 'reached': finance['credits']>0 and finance['percent']>=p} for p in (50,80,90,95)]
    daily = defaultdict(lambda: {'tokens': 0, 'cost': Decimal(0), 'interactions': 0})
    for row in interactions.annotate(day=TruncDate('created_at')).values('day').annotate(count=Count('pk')):
        daily[str(row['day'])]['interactions'] = row['count']
    components = defaultdict(lambda: {'calls': 0, 'tokens': 0, 'cost': Decimal(0), 'unknown': 0})
    user_usage=defaultdict(lambda:{'calls':0,'tokens':0,'cost':Decimal(0),'unknown':0})
    interaction_usage=defaultdict(lambda:{'calls':0,'tokens':0,'cost':Decimal(0)})
    for call in calls:
        count = (call.input_tokens or 0)+(call.output_tokens or 0)
        day = str(timezone.localdate(call.created_at))
        daily[day]['tokens'] += count
        daily[day]['cost'] += call.cost_usd or Decimal(0)
        components[call.component]['calls'] += 1
        components[call.component]['tokens'] += count
        components[call.component]['cost'] += call.cost_usd or Decimal(0)
        components[call.component]['unknown'] += call.input_tokens is None or call.output_tokens is None
        uid=call.interaction.message.conversation.user_id
        user_usage[uid]['calls']+=1; user_usage[uid]['tokens']+=count; user_usage[uid]['cost']+=call.cost_usd or Decimal(0); user_usage[uid]['unknown']+=call.input_tokens is None
        iid=str(call.interaction_id)
        interaction_usage[iid]['calls']+=1; interaction_usage[iid]['tokens']+=count; interaction_usage[iid]['cost']+=call.cost_usd or Decimal(0)
    local_steps=list(ComponentRun.objects.filter(interaction__in=interactions).values('component').annotate(executions=Count('pk'),duration=Avg('duration_ms')))
    peak = max([v['tokens'] for v in daily.values()] or [1]) or 1
    cost_peak = max([v['cost'] for v in daily.values()] or [1]) or 1
    interaction_peak = max([v['interactions'] for v in daily.values()] or [1]) or 1
    chart = [{'day': d, **v, 'width': round(v['tokens']/peak*100), 'cost_width': round(v['cost']/cost_peak*100), 'interaction_width': round(v['interactions']/interaction_peak*100)} for d,v in sorted(daily.items())]
    by_model = defaultdict(lambda: {'calls': 0, 'tokens': 0, 'cost': Decimal(0), 'unknown': 0})
    by_intent = defaultdict(lambda: {'calls': 0, 'tokens': 0, 'cost': Decimal(0), 'unknown': 0})
    for call in calls:
        for group, key in [(by_model, call.model), (by_intent, call.interaction.intent or 'não classificada')]:
            group[key]['calls'] += 1
            group[key]['tokens'] += (call.input_tokens or 0) + (call.output_tokens or 0)
            group[key]['cost'] += call.cost_usd or Decimal(0)
            group[key]['unknown'] += call.input_tokens is None or call.output_tokens is None
    for group in (by_model, by_intent, user_usage, components):
        peak = max([v['tokens'] for v in group.values()] or [1]) or 1
        for value in group.values(): value['width'] = round(value['tokens'] / peak * 100)
    return {'totals': totals, 'budget': budget, 'chart': chart, 'interaction_queryset': interactions.select_related('message__conversation').order_by('-created_at'), 'by_model': dict(by_model), 'by_intent': dict(by_intent),
        'finance': finance, 'financial_alerts': financial_alerts, 'alert_history': BudgetAlert.objects.order_by('-created_at')[:20],
        'science':science,'selected_model':policy.selected_model or settings.AGENT_MODEL,
        'external_enabled': settings.AGENT_EXTERNAL_CALLS_ENABLED,
        'user_usage':dict(user_usage),'interaction_usage':dict(interaction_usage),'local_steps':local_steps,
        'components': dict(components), 'interactions': interactions.select_related('message__conversation').order_by('-created_at')[:100],
        'filters': request.GET, 'query': request.GET.urlencode()}


@never_cache
@staff_member_required
@require_safe
def dashboard(request):
    if not request.user.has_perms(['assistant.view_interaction', 'assistant.view_llmcall']):
        raise PermissionDenied
    return render(request, 'assistant/dashboard.html', monitoring_context(request))
