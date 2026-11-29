"""Reproducible decisions; uncertainty and product heuristics remain explicit."""
import json
import math
from datetime import date
from django.utils import timezone
from pathlib import Path
from .planning import estimate
from .scientific_base import SCIENTIFIC_BASE

CATALOG = json.loads(Path(__file__).with_name('strategy_catalog.json').read_text(encoding='utf-8'))


def explain(schedule):
    facts = schedule['facts']
    estimated = schedule['estimated_minutes']
    unknown = [t['name'] for t in schedule['topics'] if 'prior' not in t.get('provided_fields', [])]
    if facts.get('effort_minutes'):
        lower = upper = facts['effort_minutes']
        explanation = 'Esforço informado por você, distribuído por prioridades e dependências; não garante domínio.'
    else:
        low_base = sum(estimate({**t, 'prior': 5 if t['name'] in unknown else t.get('prior', 0)}) for t in schedule['topics'])
        high_base = sum(estimate(t) for t in schedule['topics'])
        factor = 1 + schedule['parameters']['review_fraction']
        if schedule.get('weeks'): factor *= len(schedule['weeks'])
        lower = min(estimated, math.floor(low_base*factor/5)*5)
        upper = max(estimated, math.ceil(high_base*factor/5)*5)
        explanation = 'Intervalo de uma heurística do produto, sem calibração científica de minutos por conceito.'
        if unknown: explanation += ' Conhecimento prévio desconhecido: ' + ', '.join(unknown) + '.'
    available = schedule['available_minutes']
    deficit = max(0, estimated-available)
    pressure = estimated/available if available else None
    # Urgency depends on demand/capacity and unscheduled dependencies, not days alone.
    rules = CATALOG['urgency']
    days = max(0,(date.fromisoformat(facts['deadline'])-timezone.localdate()).days)
    complexity = max((t.get('difficulty',3) for t in schedule['topics']),default=None)
    constrained = bool(deficit or schedule['unscheduled_minutes'])
    dense_short_window = days <= rules['short_horizon_days'] and pressure is not None and pressure >= rules['high_capacity_ratio']
    uncertain_short_window = bool(unknown) and complexity is not None and complexity >= rules['uncertain_complexity'] and days <= rules['short_horizon_days'] and pressure is not None and pressure >= rules['uncertain_capacity_ratio']
    urgent = constrained or dense_short_window or uncertain_short_window
    schedule['effort_range'] = {'lower_minutes': lower, 'upper_minutes': upper,
        'provenance': 'declared' if facts.get('effort_minutes') else 'estimated', 'explanation': explanation,
        'version': 'effort-v2', 'unknown_prior': unknown}
    schedule['demand'] = {'initial_urgency': 'emergency' if urgent else 'planned',
        'emergency':urgent, 'reasons':[name for name,condition in [('capacity_or_dependencies',constrained),('dense_short_window',dense_short_window),('uncertain_short_window',uncertain_short_window)] if condition],
        'label': 'há carga ou revisões sem encaixe nas restrições atuais' if constrained else 'preparação concentrada em uma janela curta' if urgent else 'compatível com a disponibilidade confirmada',
        'deadline': facts['deadline'], 'estimated_minutes': estimated, 'available_minutes': available,
        'deficit_minutes': deficit, 'unscheduled_minutes': schedule['unscheduled_minutes'],
        'capacity_ratio': pressure, 'days_remaining':days, 'complexity_estimate':complexity, 'prior_unknown':unknown,
        'known_since': None, 'version':rules['version'], 'rules':rules,
        'limitation': 'Pressão de capacidade é uma heurística; não mede procrastinação.'}
    strategies = []
    for topic in schedule['topics']:
        kind = topic.get('content_type', 'unknown')
        rule = next(r for r in CATALOG['rules'] if kind in r['types'])
        evidence = [SCIENTIFIC_BASE['evidence'][e] for e in rule['evidence'] if SCIENTIFIC_BASE['evidence'].get(e, {}).get('status_validacao') == 'validada']
        strategies.append({'id': rule['id'], 'version': CATALOG['version'], 'topic': topic['name'],
            'instruction': rule['instruction'], 'implementation': rule['implementation'],
            'evidence': evidence, 'review_status': 'supported_general_strategy' if evidence else 'product_heuristic'})
    schedule['strategies'] = strategies
    for session in schedule['sessions']:
        if session['kind'] == 'study':
            strategy = next((s for s in strategies if s['topic'] == session['topic']), None)
            if strategy: session['strategy'] = strategy
    return schedule


def behavioral_annotations(user, schedule):
    from apps.accounts.models import BehavioralAnswer
    answers = dict(BehavioralAnswer.objects.filter(user=user, question_key__in=['B01','B02','B11']).values_list('question_key','value'))
    adaptations = []
    # Raw self-reports, never percentage scores or a diagnostic classification.
    if type(answers.get('B01')) is int and answers['B01'] >= 4:
        adaptations.append({'source':'B01','provenance':'declared','instruction':'Comece pela menor ação concreta: separe o material e tente o primeiro item da sessão.', 'basis':'Heurística do produto motivada pelo relato de dificuldade para começar; não é diagnóstico.'})
    if type(answers.get('B02')) is int and answers['B02'] <= 2:
        adaptations.append({'source':'B02','provenance':'declared','instruction':'Escolha um ambiente com menos interrupções e retome pelo último passo registrado.', 'basis':'Sugestão opcional do produto baseada em autorrelato; sem promessa de efeito individual.'})
    schedule['behavioral_adaptations'] = adaptations
    for adaptation in adaptations:
        if schedule['sessions']:
            schedule['sessions'][0].setdefault('next_actions', []).append(adaptation['instruction'])
    return schedule
