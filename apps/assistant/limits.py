"""Database-backed admission and reservations, shared by every worker process."""
from datetime import timedelta
from decimal import Decimal, ROUND_CEILING

from django.db import transaction
from django.utils import timezone

from .models import AgentPolicy, LLMCall, ModelPrice, UserQuota
from .finance import financial_snapshot, record_budget_alerts
from .temporary_limits import effective_policy, quotas_suspended


class LimitReached(Exception):
    pass


def charged_tokens(call):
    if call.status in ('succeeded', 'rejected') and call.input_tokens is not None and call.output_tokens is not None:
        return call.input_tokens + call.output_tokens
    return call.reserved_tokens  # unknown usage never becomes free


def charged_cost(call):
    return call.cost_usd if call.cost_usd is not None else call.reserved_usd


@transaction.atomic
def reserve(interaction, component, model, provider, input_bound, output_bound):
    AgentPolicy.current()
    policy = AgentPolicy.objects.select_for_update().get(pk=1)
    policy = effective_policy(policy)
    unrestricted = quotas_suspended()
    if provider == 'openai' and policy.provider_block_reason:
        raise LimitReached('As chamadas externas estão bloqueadas por um erro de autenticação ou créditos. O administrador precisa corrigir a configuração e reabilitar o provedor.')
    user = interaction.message.conversation.user
    quota = UserQuota.objects.filter(user=user).first()
    if quota and quota.disabled:
        raise LimitReached('O acesso à IA desta conta está suspenso.')
    if model not in (policy.allowed_models or ['gpt-6-luna']):
        raise LimitReached('Modelo não permitido pela política administrativa.')
    output_limit = policy.interpretation_output_tokens if component == 'document_interpretation' else policy.output_tokens
    if input_bound > policy.input_tokens or output_bound > output_limit:
        raise LimitReached('O contexto excede o limite por chamada. Reduza o pedido.')
    requested = input_bound + output_bound
    own = list(interaction.calls.all())
    if not unrestricted and (len(own) >= policy.calls_per_interaction or sum(map(charged_tokens, own)) + requested > policy.interaction_tokens):
        raise LimitReached('O limite de chamadas ou tokens desta interação foi atingido.')
    now = timezone.now()
    month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    calls = list(LLMCall.objects.filter(created_at__gte=month).select_related('interaction__message__conversation'))
    user_calls = [c for c in calls if c.interaction.message.conversation.user_id == user.pk]
    daily = [c for c in user_calls if timezone.localdate(c.created_at) == timezone.localdate(now)]
    daily_limit = quota.daily_tokens if quota else policy.daily_tokens
    monthly_limit = quota.monthly_tokens if quota else policy.monthly_tokens
    if not unrestricted and (sum(map(charged_tokens, daily)) + requested > daily_limit or sum(map(charged_tokens, user_calls)) + requested > monthly_limit):
        raise LimitReached('O assistente está temporariamente indisponível. Você pode continuar pelo painel de planejamento.')
    recent = [c for c in user_calls if c.created_at >= now - timedelta(minutes=1)]
    if not unrestricted and len(recent) >= policy.calls_per_minute:
        raise LimitReached('Aguarde um minuto antes de outra consulta à IA.')
    if not unrestricted and sum(map(charged_tokens, calls)) + requested > policy.global_monthly_tokens:
        raise LimitReached('O orçamento global de tokens foi atingido.')
    price = ModelPrice.objects.filter(model=model).order_by('-created_at', '-pk').first() if provider == 'openai' else None
    if provider == 'openai' and price is None:
        raise LimitReached('Cadastre uma versão de preços antes de ativar chamadas externas.')
    # No automatic caching is requested, but reserve the most expensive 30m input
    # rate as an additional conservative guard if the provider reports a write.
    write_rate = (price.cache_write_per_million if price.cache_write_per_million is not None else price.input_per_million*Decimal('1.25')) if price else Decimal(0)
    cost = ((Decimal(input_bound) * max(price.input_per_million, price.cached_per_million, write_rate) + Decimal(output_bound) * price.output_per_million) / 1000000) if price else Decimal(0)
    cost = cost.quantize(Decimal('.00000001'), rounding=ROUND_CEILING)
    experiment_cap = getattr(interaction, '_experiment_cost_cap', None)
    if experiment_cap is not None and sum((charged_cost(c) for c in own), Decimal(0)) + cost > experiment_cap:
        raise LimitReached('O teto financeiro deste experimento foi atingido; nenhuma chamada adicional será feita.')
    if provider == 'openai' and user.username.startswith('hybrid-stage1-') and user.email.endswith('@example.invalid'):
        if user.username.startswith('hybrid-stage1-context-20261129-'):
            context_calls=LLMCall.objects.filter(provider='openai',interaction__message__conversation__user__username__startswith='hybrid-stage1-context-20261129-')
            if sum((charged_cost(c) for c in context_calls),Decimal(0))+cost>Decimal('.05'):
                raise LimitReached('O teto acumulado autorizado de US$ 0,05 deste pedido foi atingido.')
        # The nightly authorization is cumulative across commands, stages and
        # concurrent workers. The policy row lock makes this admission atomic.
        experiment_calls = LLMCall.objects.filter(provider='openai', interaction__message__conversation__user__username__startswith='hybrid-stage1-')
        if sum((charged_cost(c) for c in experiment_calls), Decimal(0)) + cost > Decimal('.50'):
            raise LimitReached('O teto cumulativo autorizado de US$ 0,50 foi atingido. Nenhuma chamada adicional será feita.')
    if provider == 'openai':
        budget = financial_snapshot(policy)
        if budget['committed'] >= budget['stop'] or budget['committed'] + cost > budget['stop']:
            raise LimitReached('Bloqueio financeiro preventivo: a próxima chamada excederia o saldo autorizado. A reserva de segurança será preservada; apenas novas compras registradas manualmente ampliam o orçamento.')
    call = LLMCall.objects.create(interaction=interaction, component=component, provider=provider, model=model,
                                  reserved_tokens=requested, reserved_usd=cost, price=price)
    if provider == 'openai':
        record_budget_alerts(financial_snapshot(policy))
    return call


@transaction.atomic
def settle(call, usage, duration_ms):
    """Cached/reasoning counts are subsets, never added again to totals."""
    AgentPolicy.objects.select_for_update().get(pk=1)
    fields = {'status': 'succeeded', 'duration_ms': duration_ms}
    for key in ('input_tokens', 'output_tokens', 'cached_tokens', 'reasoning_tokens', 'cache_write_tokens', 'cache_write_12h_tokens'):
        value = usage.get(key)
        fields[key] = value if type(value) is int and value >= 0 else None
    if fields['input_tokens'] is not None and fields['output_tokens'] is not None and call.price:
        cached = min(fields['cached_tokens'] or 0, fields['input_tokens'])
        writes = min(fields['cache_write_tokens'] or 0, fields['input_tokens']-cached)
        writes_long = min(fields['cache_write_12h_tokens'] or 0, writes)
        write_rate = call.price.cache_write_per_million if call.price.cache_write_per_million is not None else call.price.input_per_million*Decimal('1.25')
        long_rate = call.price.cache_write_12h_per_million if call.price.cache_write_12h_per_million is not None else call.price.input_per_million*Decimal('2.5')
        fields['cost_usd'] = ((Decimal(fields['input_tokens']-cached-writes)*call.price.input_per_million + Decimal(cached)*call.price.cached_per_million + Decimal(writes-writes_long)*write_rate + Decimal(writes_long)*long_rate + Decimal(fields['output_tokens'])*call.price.output_per_million) / 1000000).quantize(Decimal('.00000001'), rounding=ROUND_CEILING)
    elif call.provider == 'mock':
        fields['cost_usd'] = Decimal(0)
    LLMCall.objects.filter(pk=call.pk).update(**fields)
    if call.provider == 'openai':
        record_budget_alerts()


@transaction.atomic
def reject_call(call, error_code, duration_ms):
    """HTTP rejections before generation have known zero use; no raw error body."""
    policy = AgentPolicy.objects.select_for_update().get(pk=1)
    LLMCall.objects.filter(pk=call.pk, status='reserved').update(status='rejected', input_tokens=0,
        output_tokens=0, cost_usd=0, duration_ms=duration_ms, error_code=error_code)
    if error_code in ('authentication', 'insufficient_credit', 'permission'):
        policy.provider_block_reason = error_code
        policy.save(update_fields=['provider_block_reason','updated_at'])
