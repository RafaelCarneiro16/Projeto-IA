"""Lifetime prepaid budget. No clock, renewals, subscriptions, or external payments."""
from decimal import Decimal

from django.db.models import Sum

from .models import AgentPolicy, BudgetAlert, CreditPurchase, LLMCall


def financial_snapshot(policy=None):
    policy = policy or AgentPolicy.current()
    credits = CreditPurchase.objects.aggregate(total=Sum('amount_usd'))['total'] or Decimal(0)
    # Successful known usage replaces its reservation. Unknown/ongoing usage stays
    # committed forever unless explicitly reconciled, including previous months.
    calls = LLMCall.objects.filter(provider='openai')
    consumed = Decimal(0)
    reserved = Decimal(0)
    tokens = 0
    unknown = 0
    for call in calls.iterator():
        if call.cost_usd is not None:
            consumed += call.cost_usd
        else:
            reserved += call.reserved_usd
            unknown += 1
        if call.input_tokens is not None and call.output_tokens is not None:
            tokens += call.input_tokens + call.output_tokens
    margin = policy.financial_safety_margin_usd
    stop = max(Decimal(0), credits-margin)
    committed = consumed+reserved
    return {'credits': credits, 'consumed': consumed, 'reserved': reserved, 'committed': committed,
        'balance': max(Decimal(0), credits-committed), 'available': max(Decimal(0), stop-committed),
        'margin': margin, 'stop': stop, 'tokens': tokens, 'unknown': unknown,
        'percent': committed/credits*100 if credits else Decimal(0), 'blocked': committed>=stop,
        'provider_block_reason': policy.provider_block_reason}


def record_budget_alerts(snapshot=None):
    snapshot = snapshot or financial_snapshot()
    if snapshot['credits']:
        for threshold in (50,80,90,95):
            if snapshot['committed'] >= snapshot['credits']*Decimal(threshold)/100:
                BudgetAlert.objects.get_or_create(threshold=threshold, credits_usd=snapshot['credits'],
                    defaults={'committed_usd': snapshot['committed']})
