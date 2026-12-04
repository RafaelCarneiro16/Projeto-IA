"""Expiring local quota override; never changes stored policy or financial credit."""
from copy import copy

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime


def quotas_suspended():
    value = getattr(settings, 'AGENT_UNRESTRICTED_UNTIL', '')
    deadline = parse_datetime(value) if value else None
    return bool(deadline and timezone.is_aware(deadline) and timezone.now() < deadline)


def effective_policy(policy):
    if not quotas_suspended():
        return policy
    policy = copy(policy)
    # Finite per-request bounds keep requests within a manageable model context.
    policy.input_tokens = max(policy.input_tokens, 200000)
    policy.context_chars = max(policy.context_chars, 120000)
    policy.output_tokens = max(policy.output_tokens, 16000)
    policy.interpretation_output_tokens = max(policy.interpretation_output_tokens, 16000)
    return policy
