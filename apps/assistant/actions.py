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
    extra_task_ids=[]
    extra_event_ids=[]
    if proposal.data.get('extra_operations'):
        from apps.study_plans.models import StudyTask
        before_tasks=set(StudyTask.objects.filter(user=user).values_list('pk',flat=True))
        before_events=set(Event.objects.filter(user=user).values_list('pk',flat=True))
        from .calendar_actions import apply
        apply(user,proposal.data['extra_operations'],proposal.data.get('extra_targets'),conversation=proposal.conversation)
        extra_task_ids=list(StudyTask.objects.filter(user=user).exclude(pk__in=before_tasks).values_list('pk',flat=True))
        extra_event_ids=list(Event.objects.filter(user=user).exclude(pk__in=before_events).values_list('pk',flat=True))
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
    if facts.get('semester_source') != current_facts.get('semester_source'):
        raise ValidationError('O semestre mudou depois desta proposta. Gere uma nova prévia.')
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
            if s.get('strategy'):
                description += ' ' + s['strategy']['instruction']
        event = Event.objects.create(
            user=user, title=title[:180], description=description,
            start=datetime.fromisoformat(s['start']), end=datetime.fromisoformat(s['end']),
            source='planner', category=category,
        )
        s['event_id'] = event.pk
        proposal.events.add(event)
    if proposal.replaces_id:
        PlanProposal.objects.filter(pk=proposal.replaces_id).update(status='replaced')
    proposal.status = 'confirmed'
    proposal.confirmed_at = timezone.now()
    proposal.save(update_fields=['status', 'confirmed_at', 'data'])
    from apps.study_plans.integration import attach_confirmed_proposal
    attach_confirmed_proposal(proposal)
    if proposal.demand_id and proposal.data['facts'].get('deadline_at'):
        for event in Event.objects.filter(user=user,pk__in=extra_event_ids,category__in=['exam','assignment']):
            if event.start==datetime.fromisoformat(proposal.data['facts']['deadline_at']):
                from .models import LearningDemand
                separate=LearningDemand.objects.filter(user=user,source_event=event).exclude(pk=proposal.demand_id).first()
                if separate and not separate.plans.exists() and not separate.proposals.exists():separate.delete()
                proposal.demand.source_event=event;proposal.demand.save(update_fields=['source_event','updated_at'])
                proposal.data['facts']['deadline_source']['event_id']=event.pk
                proposal.conversation.context['deadline_source']={'event_id':event.pk,'title':event.title}
                proposal.save(update_fields=['data'])
    if extra_task_ids:
        from apps.study_plans.models import StudyTask
        for task in StudyTask.objects.filter(user=user,pk__in=extra_task_ids).select_related('plan'):
            operation=next((op for op in proposal.data['extra_operations'] if op['action'] in ('create_task','create_goal') and op.get('title')==task.title and op.get('objective')==task.plan.objective),{})
            if operation.get('plan_related') is not False and task.due_date<=proposal.study_plan.deadline:
                if task.due_date<proposal.study_plan.start_date:
                    proposal.study_plan.start_date=task.due_date;proposal.study_plan.save(update_fields=['start_date','updated_at'])
                old=task.plan;task.plan=proposal.study_plan;task.save()
                if not old.tasks.exists():
                    old_demand=old.demand;old.delete()
                    if old_demand and old_demand.pk!=proposal.demand_id and not old_demand.plans.exists() and not old_demand.proposals.exists() and not old_demand.source_event_id:old_demand.delete()
    if proposal.demand_id:
        from .models import LearningDemand
        LearningDemand.objects.filter(pk=proposal.demand_id,user=user).update(status='active')
        proposal.study_plan.demand=proposal.demand
        proposal.study_plan.save(update_fields=['demand','updated_at'])
    if proposal.replaces_id:
        from apps.study_plans.models import StudyPlan
        StudyPlan.objects.filter(source_proposal_id=proposal.replaces_id,user=user).update(status='paused')
    AgentAudit.objects.create(actor=user, action='calendar.confirm', target=str(proposal.pk))
    proposal.conversation.context.pop('_extra_operations',None)
    proposal.conversation.context['_flow']={**proposal.conversation.context.get('_flow',{}),'stage':'saved'}
    proposal.conversation.context['_flow']['proposal_ref']={'id':str(proposal.pk),'version':1,'type':'plan'}
    proposal.conversation.save(update_fields=['context','updated_at'])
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
