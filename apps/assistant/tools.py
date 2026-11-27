"""Allowlisted read-only tools. Identity always comes from the interaction."""
import json

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.calendar_app.models import Event
from .planning import profile_facts

CONTEXT_TOOL = {'type': 'function', 'name': 'get_study_context',
    'description': 'Consulta objetivo e disponibilidade declarada da conta atual. Somente leitura. Nunca cria eventos.',
    'parameters': {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False}, 'strict': True}


def execute_read_tool(interaction, name, arguments):
    if name != 'get_study_context' or json.loads(arguments) != {}:
        raise ValidationError('Ferramenta ou argumentos não autorizados.')
    conversation = interaction.message.conversation
    interaction.components = list(dict.fromkeys(interaction.components + ['tool:get_study_context']))
    facts, profile = profile_facts(conversation.user, conversation)
    # No unrelated personal details or raw calendar descriptions leave the backend.
    return {'objective': facts.get('objective'), 'availability': facts.get('availability', []),
        'preferred_study_minutes': profile.preferred_study_minutes if profile else None,
        'upcoming_commitment_count': Event.objects.filter(user=conversation.user, end__gt=timezone.now()).count()}
