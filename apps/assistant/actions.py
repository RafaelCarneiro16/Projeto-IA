"""Only this backend tool can execute proposed calendar writes."""
from datetime import datetime

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.calendar_app.models import Event
from .models import AgentAudit, PlanProposal
from .planning import build_schedule, busy_times, profile_facts, completed_progress, enrich_from_materials, parameters


@transaction.atomic
def confirm_proposal(user, proposal_id):
    # Serialize all agent confirmations for this user, including different proposals.
    get_user_model().objects.select_for_update().get(pk=user.pk)
    proposal = PlanProposal.objects.select_for_update().select_related('conversation').get(pk=proposal_id, conversation__user=user)
    if proposal.status == 'confirmed':
        return proposal, False
    if proposal.status != 'pending':
        raise ValidationError('Esta proposta foi cancelada ou substituída.')
    sessions = proposal.data.get('sessions', [])
    if not sessions:
        raise ValidationError('Não há sessões para adicionar ao calendário.')
    old_events = []
    progress = {}
    if proposal.replaces_id:
        previous = PlanProposal.objects.select_for_update().get(pk=proposal.replaces_id, conversation__user=user)
        if previous.status != 'confirmed':
            raise ValidationError('O plano anterior foi alterado; gere uma nova proposta.')
        old_events = list(previous.events.filter(user=user, status=Event.Status.PLANNED, start__gt=timezone.now()).values_list('pk', flat=True))
        progress = completed_progress(previous)
    facts = proposal.data['facts']
    current_parameters,current_references=parameters()
    if proposal.data['parameters']!=current_parameters or proposal.data.get('references',[])!=current_references:
        raise ValidationError('As regras ou evidências usadas nesta proposta mudaram. Gere uma nova prévia.')
    # Recheck saved profile availability unless explicitly provided in conversation.
    current_facts, profile = profile_facts(user, proposal.conversation)
    if facts.get('deadline_source') and current_facts.get('deadline_at')!=facts.get('deadline_at'):
        raise ValidationError('A avaliação usada como prazo mudou. Gere uma nova prévia.')
    for key in ('availability','preferred_shift'):
        facts = {**facts, key: current_facts.get(key, [] if key=='availability' else 'no_preference')}
    fresh = build_schedule(facts, busy_times(user, exclude_ids=old_events), session_minutes=profile.preferred_study_minutes if profile else 25,
                           daily_limit=profile.max_daily_study_minutes if profile else 180, params=proposal.data['parameters'], progress=progress)
    # Compare only calendar-significant fields; never silently shift a preview.
    identity = lambda items: [(s['topic'], s['kind'], s['start'], s['end']) for s in items]
    if identity(fresh['sessions']) != identity(sessions):
        raise ValidationError('A disponibilidade, o horário atual ou a agenda mudou. Gere uma nova prévia antes de confirmar.')
    for s in sessions:
        start, end = datetime.fromisoformat(s['start']), datetime.fromisoformat(s['end'])
        if start <= timezone.now() or Event.objects.filter(user=user, start__lt=end, end__gt=start).exclude(pk__in=old_events).exists():
            raise ValidationError('Foi detectado um conflito de horários. Gere uma nova prévia.')
    if old_events:
        Event.objects.filter(pk__in=old_events, user=user).delete()
    for s in sessions:
        event = Event.objects.create(user=user, title=f"{'Revisão' if s['kind']=='review' else 'Estudo'}: {s['topic']}"[:180],
            description=f'Planejamento ELEVA confirmado. Proposta {proposal.pk}.', start=datetime.fromisoformat(s['start']), end=datetime.fromisoformat(s['end']), source='planner', category='study')
        proposal.events.add(event)
    if proposal.replaces_id:
        PlanProposal.objects.filter(pk=proposal.replaces_id).update(status='replaced')
    proposal.status = 'confirmed'
    proposal.confirmed_at = timezone.now()
    proposal.save(update_fields=['status', 'confirmed_at'])
    AgentAudit.objects.create(actor=user, action='calendar.confirm', target=str(proposal.pk))
    return proposal, True


@transaction.atomic
def cancel_proposal(user, proposal_id):
    proposal = PlanProposal.objects.select_for_update().get(pk=proposal_id, conversation__user=user)
    if proposal.status == 'confirmed':
        raise ValidationError('Este plano já foi confirmado. Gerencie suas atividades na agenda.')
    if proposal.status == 'pending':
        proposal.status = 'cancelled'
        proposal.save(update_fields=['status'])
        AgentAudit.objects.create(actor=user, action='proposal.cancel', target=str(proposal.pk))
    return proposal
