"""Only this backend tool can execute proposed calendar writes."""
from datetime import datetime

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.calendar_app.models import Event
from .models import AgentAudit, PlanProposal
from .planning import (
    EXPLICIT_BREAK_MINUTES, apply_scientific_adaptations, build_schedule, busy_times, profile_facts, profile_scientific_rules,
    scientific_session_minutes, completed_progress, enrich_from_materials, parameters,
)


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
    study_answers, scientific_rules = profile_scientific_rules(user)
    if proposal.data.get('scientific_rule_ids', []) != [rule['id'] for rule in scientific_rules]:
        raise ValidationError('Suas respostas ou regras científicas mudaram. Gere uma nova prévia.')
    # Recheck saved profile availability unless explicitly provided in conversation.
    current_facts, profile = profile_facts(user, proposal.conversation)
    if facts.get('deadline_source') and current_facts.get('deadline_at')!=facts.get('deadline_at'):
        raise ValidationError('A avaliação usada como prazo mudou. Gere uma nova prévia.')
    def assessment_metadata(topics):
        return [
            (topic.get('name'), topic.get('assessment_deadline'), topic.get('assessment_weight'))
            for topic in topics if isinstance(topic, dict)
        ]
    if assessment_metadata(facts.get('topics', [])) != assessment_metadata(current_facts.get('topics', [])):
        raise ValidationError('Os prazos ou pesos das avaliações mudaram. Gere uma nova prévia.')
    for key in ('availability','preferred_shift'):
        facts = {**facts, key: current_facts.get(key, [] if key=='availability' else 'no_preference')}
    prefer_earlier = any(rule['action']['tipo'] == 'evitar_faixa_horaria' for rule in scientific_rules)
    spread_reviews = any(rule['action']['tipo'] == 'distribuir_revisoes' for rule in scientific_rules)
    prioritize_assessments = any(rule['action']['tipo'] == 'ordenar_prioridade' for rule in scientific_rules)
    prioritize_missed = any(rule['action']['tipo'] == 'replanejar_falha' for rule in scientific_rules)
    break_duration = EXPLICIT_BREAK_MINUTES if any(rule['action']['tipo'] == 'inserir_pausa' for rule in scientific_rules) else None
    fresh = build_schedule(
        facts, busy_times(user, exclude_ids=old_events),
        session_minutes=scientific_session_minutes(profile.preferred_study_minutes if profile else 25, study_answers, scientific_rules),
        daily_limit=profile.max_daily_study_minutes if profile else 180, params=proposal.data['parameters'],
        progress=progress, prefer_earlier=prefer_earlier, spread_reviews=spread_reviews,
        prioritize_assessments=prioritize_assessments, prioritize_missed=prioritize_missed,
        break_duration=break_duration,
    )
    apply_scientific_adaptations(fresh, scientific_rules)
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
        description = f'Planejamento ELEVA confirmado. Proposta {proposal.pk}.'
        category = Event.Category.BREAK if s['kind'] == 'break' else Event.Category.STUDY
        if s['kind'] == 'break':
            title = 'Pausa entre blocos'
            description += ' Pausa curta planejada; a duração é uma configuração do planejador, não um intervalo ideal comprovado.'
        else:
            title = f"{'Revisão' if s['kind']=='review' else 'Estudo'}: {s['topic']}"
            if s.get('self_test'):
                description += f" {s['self_test']['instruction']}"
            if s.get('implementation_intention'):
                description += f" {s['implementation_intention']}"
            if s.get('material_steps'):
                source_steps = '; '.join(
                    f"{step['title']} ({step['source']}, p. {step['page']})"
                    for step in s['material_steps']
                )
                description += f' Etapas extraídas do material: {source_steps}.'
        event = Event.objects.create(
            user=user, title=title[:180], description=description,
            start=datetime.fromisoformat(s['start']), end=datetime.fromisoformat(s['end']),
            source='planner', category=category,
        )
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
