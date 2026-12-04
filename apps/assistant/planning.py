"""Deterministic, experimental scheduling heuristics. No LLM dependency."""
from datetime import date, datetime, timedelta, time
import math
import re

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import StudentProfile
from apps.academics.models import Subject, Semester
from apps.calendar_app.models import Event
from apps.planner.availability import Slot, merge_slots
from apps.planner.models import AvailabilityWindow
from .models import PlanningRule
from .scientific_base import validated_rules_for

DEFAULTS = {'difficulty_weight': 1, 'relevance_weight': 2, 'review_fraction': .2, 'break_minutes': 5}
EXPLICIT_BREAK_MINUTES = 5


def validate_facts(data):
    if not isinstance(data, dict):
        raise ValidationError('Informe os dados do planejamento como um objeto.')
    result = {}
    if 'planning_mode' in data:
        if data['planning_mode'] not in ('exam','project','semester','ongoing'):
            raise ValidationError('Modalidade de planejamento inválida.')
        result['planning_mode'] = data['planning_mode']
    if 'semester_id' in data:
        if type(data['semester_id']) is not int or data['semester_id'] < 1:
            raise ValidationError('Selecione o semestre que deseja acompanhar.')
        result['semester_id'] = data['semester_id']
    if 'effort_minutes' in data:
        if type(data['effort_minutes']) is not int or not 15 <= data['effort_minutes'] <= 100000:
            raise ValidationError('Informe o esforço em minutos, entre 15 e 100000.')
        result['effort_minutes'] = data['effort_minutes']
    if 'objective' in data:
        if not isinstance(data['objective'], str) or len(data['objective']) > 500:
            raise ValidationError('Objetivo inválido (máximo 500 caracteres).')
        result['objective'] = data['objective'].strip()
    for field in ('deadline', 'start_date'):
        if data.get(field):
            try:
                parsed = date.fromisoformat(data[field])
            except (ValueError, TypeError):
                raise ValidationError('Use datas no formato AAAA-MM-DD.') from None
            if parsed < timezone.localdate() or parsed > timezone.localdate() + timedelta(days=180):
                raise ValidationError('O período deve estar entre hoje e os próximos 180 dias.')
            result[field] = parsed.isoformat()
    if 'topics' in data:
        if not isinstance(data['topics'], list) or len(data['topics']) > 50:
            raise ValidationError('Informe até 50 conteúdos.')
        topics = []
        for item in data['topics']:
            if isinstance(item, str):
                item = {'name': item}
            if not isinstance(item, dict) or not isinstance(item.get('name'), str) or not 1 <= len(item['name'].strip()) <= 140:
                raise ValidationError('Cada conteúdo precisa de um nome de até 140 caracteres.')
            topic = {'name': item['name'].strip()}
            if 'content_type' in item:
                if item['content_type'] not in ('conceptual', 'procedural', 'project', 'research', 'presentation', 'programming', 'unknown'):
                    raise ValidationError('Tipo de conteúdo inválido.')
                topic['content_type'] = item['content_type']
            for key, low, high, default in [('difficulty', 1, 5, 3), ('relevance', 1, 5, 3), ('prior', 0, 5, 0), ('exercises', 0, 100, 0), ('concepts', 1, 100, 3)]:
                value = item.get(key, default)
                if type(value) is not int or not low <= value <= high:
                    raise ValidationError(f'{key} fora do intervalo permitido.')
                topic[key] = value
            dependencies = item.get('prerequisites', [])
            if not isinstance(dependencies, list) or len(dependencies) > 20 or any(not isinstance(d, str) or len(d) > 140 for d in dependencies):
                raise ValidationError('Pré-requisitos inválidos.')
            topic['prerequisites'] = dependencies
            topic['provided_fields'] = [key for key in ('concepts', 'exercises', 'difficulty', 'prior', 'relevance') if key in item]
            # Preserve explicit-field metadata when validating an existing context.
            if isinstance(item.get('provided_fields'), list):
                topic['provided_fields'] = [key for key in item['provided_fields'] if key in ('concepts','exercises','difficulty','prior','relevance')]
            topics.append(topic)
        if len({t['name'].casefold() for t in topics}) != len(topics):
            raise ValidationError('Não repita conteúdos na mesma proposta.')
        result['topics'] = topics
    if 'availability' in data:
        if not isinstance(data['availability'], list) or len(data['availability']) > 28:
            raise ValidationError('Informe até 28 janelas semanais.')
        windows = []
        for item in data['availability']:
            try:
                weekday = item['weekday']
                if type(weekday) is not int or not 0 <= weekday <= 6:
                    raise ValueError()
                start, end = time.fromisoformat(item['start']), time.fromisoformat(item['end'])
                if start.tzinfo or end.tzinfo or start.second or end.second or start >= end:
                    raise ValueError()
                if Slot(weekday, start, end).minutes < 15:
                    raise ValueError()
            except (KeyError, TypeError, ValueError):
                raise ValidationError('Disponibilidade inválida: dia 0–6 e horários HH:MM, mínimo 15 minutos.') from None
            windows.append({'weekday': weekday, 'start': start.isoformat(), 'end': end.isoformat()})
        result['availability'] = windows
    return result


def enrich_from_materials(conversation, topics):
    """Local material signals, explicitly experimental and bounded to 600 chunks."""
    from .documents import tokenize
    from .models import DocumentChunk
    chunks = list(DocumentChunk.objects.filter(document__conversation=conversation, document__status__in=['ready','partial']).select_related('document').order_by('pk')[:600])
    chunk_terms={c.pk:tokenize(c.text) for c in chunks}
    enriched = []
    for topic in topics:
        candidate = dict(topic)
        terms = tokenize(topic['name'])
        relevant = [c for c in chunks if terms & chunk_terms[c.pk]]
        if relevant:
            text = ' '.join(c.text for c in relevant)
            words = re.findall(r'\w+', text)
            exercises = len(re.findall(r'\b(exerc[ií]cio|quest[aã]o|calcule|demonstre)\b', text, re.I))
            provided = topic.get('provided_fields', [])
            if 'concepts' not in provided:
                candidate['concepts'] = max(topic.get('concepts',3),min(50,len(words)//80+1))
            if 'exercises' not in provided:
                candidate['exercises'] = max(topic.get('exercises',0),min(100,exercises))
            if 'difficulty' not in provided:
                scores=[c.document.analysis.get('complexity_estimate',3) for c in relevant]
                candidate['difficulty']=max(topic.get('difficulty',3),round(sum(scores)/len(scores)))
            candidate['material_signals'] = {'matched_chunks': len(relevant), 'words': len(words), 'exercise_signals': exercises,
                'sources': list(dict.fromkeys(c.document.name for c in relevant)), 'limited_sample': len(chunks)==600,
                'method': 'Sinais locais experimentais; conceitos e exercícios precisam de revisão.'}
            steps = []
            seen = set()
            for chunk in relevant:
                for line in chunk.text.splitlines():
                    match = re.match(r'^\s*(?:#{1,6}\s+|\d+(?:\.\d+)*[.)]?\s+|[-•]\s+)(.{5,120})\s*$', line)
                    if not match:
                        continue
                    title = match.group(1).strip(' .:-')
                    key = re.sub(r'\W+', ' ', title.casefold()).strip()
                    if len(title) < 5 or not key or key in seen:
                        continue
                    seen.add(key)
                    steps.append({'title': title, 'source': chunk.document.name, 'page': chunk.page})
                    if len(steps) == 6:
                        break
                if len(steps) == 6:
                    break
            if len(steps) >= 2:
                candidate['material_steps'] = steps
        enriched.append(candidate)
    return enriched


def profile_facts(user, conversation):
    profile = StudentProfile.objects.filter(user=user).first()
    facts = dict(conversation.context)
    if facts.get('planning_mode') == 'semester':
        terms = Semester.objects.filter(user=user,end_date__gte=timezone.localdate())
        if facts.get('semester_id'): terms=terms.filter(pk=facts['semester_id'])
        terms=list(terms[:2])
        if len(terms)==1:
            term=terms[0]
            facts.setdefault('objective','Acompanhar o semestre '+term.name)
            facts.setdefault('deadline',term.end_date.isoformat())
            facts['semester_source']={'id':term.pk,'end_date':term.end_date.isoformat()}
            if not facts.get('topics'):
                facts['topics']=validate_facts({'topics':[{'name':s.name,'difficulty':s.difficulty} for s in Subject.objects.filter(user=user,semester=term)[:50]]})['topics']
    if facts.get('deadline') and date.fromisoformat(facts['deadline'])<timezone.localdate():
        facts.pop('deadline',None); facts.pop('deadline_at',None)
    if not facts.get('objective') and profile and profile.study_goal:
        facts['objective'] = profile.study_goal
    if 'availability' not in facts:
        facts['availability'] = [{'weekday': w.weekday, 'start': w.start_time.isoformat(), 'end': w.end_time.isoformat()} for w in AvailabilityWindow.objects.filter(user=user)]
    if not facts.get('topics') and not facts.get('_semantic_dialogue'):
        facts['topics'] = [{'name': s.name, 'difficulty': s.difficulty, 'relevance': 3, 'prior': 0, 'concepts': 3, 'exercises': 0, 'prerequisites': [],'provided_fields':['difficulty']} for s in Subject.objects.filter(user=user)[:50]]
    if profile:
        facts['preferred_shift']=profile.peak_shift
    if facts.get('objective'):
        from .intents import normalize
        objective=normalize(facts['objective'])
        assessments=list(Event.objects.filter(
            user=user,
            category__in=(Event.Category.EXAM, Event.Category.ASSIGNMENT),
            start__gt=timezone.now(),
        ).select_related('subject').order_by('start')[:200])
        for topic in facts.get('topics', []):
            if not isinstance(topic, dict):
                continue
            topic_name=normalize(str(topic.get('name') or ''))
            if not topic_name:
                continue
            for event in assessments:
                labels=[event.title]
                if event.subject_id:
                    labels.append(event.subject.name)
                if any(normalize(label)==topic_name for label in labels):
                    topic['assessment_deadline']=timezone.localdate(event.start).isoformat()
                    if event.weight is not None:
                        topic['assessment_weight']=event.weight
                    break
        exams=[]
        for event in assessments:
            topic=normalize(event.subject.name) if event.subject_id else normalize(event.title)
            if topic and topic in objective:
                exams.append(event)
        if len(exams)==1 and (not facts.get('deadline') or timezone.localdate(exams[0].start)<=date.fromisoformat(facts['deadline'])):
            facts['deadline']=timezone.localdate(exams[0].start).isoformat()
            facts['deadline_at']=exams[0].start.isoformat()
            facts['deadline_source']={'event_id':exams[0].pk,'title':exams[0].title}
    return facts, profile


def profile_scientific_rules(user):
    from apps.planner.models import StudyStyleAnswer
    from apps.planner.style import QUESTION_KEYS

    answers = {
        answer.question_key: answer.value
        for answer in StudyStyleAnswer.objects.filter(user=user, question_key__in=QUESTION_KEYS)
    }
    return answers, validated_rules_for(answers)


def scientific_session_minutes(session_minutes, answers, rules):
    """Apply only the user's declared focus limit when its rule has been validated."""
    focus_rule = next(
        (rule for rule in rules if rule["action"]["tipo"] == "limitar_bloco"),
        None,
    )
    if not focus_rule:
        return session_minutes
    limits = {"ate_20": 20, "20_40": 40, "40_60": 60, "1_2h": 120}
    declared_limit = limits.get(answers.get("Q10"))
    return min(session_minutes, declared_limit) if declared_limit else session_minutes


def _tag_rule(session, rule_id):
    rule_ids = session.setdefault('scientific_rule_ids', [])
    if rule_id not in rule_ids:
        rule_ids.append(rule_id)


def _insert_break_events(schedule, rule_id, busy):
    minutes = schedule.get('pause_duration_minutes', schedule['parameters'].get('break_minutes', 0))
    if minutes <= 0:
        return []
    sessions = sorted(schedule['sessions'], key=lambda item: item['start'])
    breaks = []
    for previous, following in zip(sessions, sessions[1:]):
        if previous['kind'] not in ('study', 'review') or following['kind'] not in ('study', 'review'):
            continue
        end = datetime.fromisoformat(previous['end'])
        start = datetime.fromisoformat(following['start'])
        gap = int((start - end).total_seconds() // 60)
        if gap != minutes or end.date() != start.date():
            continue
        if any(busy_start < start and busy_end > end for busy_start, busy_end in busy):
            continue
        pause = {
            'topic': previous['topic'],
            'kind': 'break',
            'priority': previous.get('priority', 0),
            'start': end.isoformat(),
            'end': start.isoformat(),
            'minutes': gap,
            'scientific_rule_ids': [rule_id],
        }
        breaks.append(pause)
    schedule['sessions'] = sorted(sessions + breaks, key=lambda item: item['start'])
    schedule['pause_minutes'] = sum(item['minutes'] for item in breaks)
    return breaks


def apply_scientific_adaptations(schedule, rules, *, busy=()):
    """Apply validated rules to the proposal and report only effects the plan contains."""
    adaptations = []
    for rule in rules:
        action = rule['action']
        action_type = action['tipo']
        applied = False
        study_sessions = [session for session in schedule['sessions'] if session['kind'] == 'study']

        if action_type == 'inserir_sessao' and action['parametros'].get('sessao') == 'autoteste':
            by_topic = {}
            for session in study_sessions:
                if session['minutes'] >= 10:
                    by_topic.setdefault(session['topic'], []).append(session)
            for sessions in by_topic.values():
                session = max(sessions, key=lambda item: item['start'])
                session['self_test'] = {
                    'minutes': 5,
                    'instruction': 'Reserve os últimos 5 minutos para responder perguntas sem consultar o material.',
                }
                _tag_rule(session, rule['id'])
                applied = True
            if applied:
                schedule['warnings'].append(
                    'O autoteste ocupa os últimos 5 minutos de um bloco; essa duração é uma escolha experimental, não um valor ideal comprovado.'
                )
        elif action_type == 'distribuir_revisoes':
            review_sessions = [session for session in schedule['sessions'] if session['kind'] == 'review']
            for session in review_sessions:
                _tag_rule(session, rule['id'])
            applied = bool(review_sessions and schedule.get('spread_reviews'))
        elif action_type == 'limitar_bloco':
            applied = bool(study_sessions)
        elif action_type == 'antecipar_inicio':
            if study_sessions:
                first_date = min(session['start'] for session in study_sessions)[:10]
                for session in study_sessions:
                    if session['start'][:10] == first_date:
                        _tag_rule(session, rule['id'])
                applied = True
        elif action_type == 'sinalizar_ambiente':
            applied = bool(schedule['sessions'])
        elif action_type == 'ordenar_prioridade':
            if schedule.get('prioritize_assessments'):
                for session in study_sessions:
                    _tag_rule(session, rule['id'])
                applied = bool(study_sessions)
        elif action_type == 'fixar_horario':
            for session in schedule['sessions']:
                if session['kind'] in ('study', 'review'):
                    start = timezone.localtime(datetime.fromisoformat(session['start']))
                    session['implementation_intention'] = (
                        f'Se chegar o horário planejado ({start.strftime("%H:%M")}), '
                        f'então comece a sessão de {session["topic"]}.'
                    )
                    _tag_rule(session, rule['id'])
                    applied = True
        elif action_type == 'replanejar_falha':
            missed_topics = {item['topic'] for item in schedule.get('progress', {}).get('missed_sessions', [])}
            for session in schedule['sessions']:
                if session['kind'] in ('study', 'review') and session['topic'] in missed_topics:
                    _tag_rule(session, rule['id'])
                    applied = True
            if applied:
                schedule['warnings'].append(
                    'Conteúdos de blocos marcados como não cumpridos foram considerados novamente nos horários disponíveis.'
                )
        elif action_type == 'inserir_pausa':
            applied = bool(_insert_break_events(schedule, rule['id'], busy))
            if not applied:
                schedule['warnings'].append(
                    'Não houve dois blocos consecutivos que permitissem inserir um evento de pausa nesta proposta.'
                )
        elif action_type == 'evitar_faixa_horaria':
            applied = bool(schedule.get('prefer_earlier') and schedule['sessions'])
        elif action_type == 'restricao_metodo':
            schedule.setdefault('restrictions', []).append('nao_inferir_metodo_por_estilo_de_aprendizagem')
            applied = bool(schedule['sessions'])
        elif action_type == 'restricao_mensagem':
            applied = bool(schedule['sessions'])
        elif action_type == 'dividir_em_passos':
            for session in study_sessions:
                topic = next((item for item in schedule['topics'] if item['name'] == session['topic']), None)
                steps = topic.get('material_steps', []) if topic else []
                if steps:
                    session['material_steps'] = steps
                    _tag_rule(session, rule['id'])
                    applied = True
            if not applied:
                schedule['warnings'].append(
                    'Não foram encontrados títulos ou listas estruturadas nos materiais enviados; nenhuma etapa foi inventada.'
                )

        if applied:
            adaptation = {key: value for key, value in rule.items() if key != 'action'}
            if action_type == 'inserir_sessao':
                adaptation['message'] = (
                    'Reservei os últimos 5 minutos de um bloco por conteúdo para um autoteste sem consulta. '
                    'A duração é uma heurística ajustável, não uma recomendação científica universal.'
                )
            elif action_type == 'antecipar_inicio':
                adaptation['message'] = (
                    'Usei o primeiro dia com disponibilidade dentro do período escolhido, para aproveitar melhor '
                    'o tempo e permitir revisões posteriores.'
                )
            elif action_type == 'fixar_horario':
                adaptation['message'] = (
                    'Incluí uma intenção “se-então” em cada sessão. Ative os lembretes do navegador abaixo '
                    'se quiser receber avisos enquanto esta página estiver aberta.'
                )
            elif action_type == 'replanejar_falha':
                adaptation['message'] = (
                    'Replanejei conteúdos de blocos marcados como não cumpridos, preservando o progresso registrado.'
                )
            elif action_type == 'restricao_metodo':
                adaptation['message'] = (
                    'Não escolhi métodos de estudo com base em rótulos de estilo de aprendizagem.'
                )
            elif action_type == 'dividir_em_passos':
                adaptation['message'] = (
                    'Mostrei apenas etapas estruturadas encontradas nos materiais enviados, com sua fonte e página.'
                )
            adaptations.append(adaptation)
    return adaptations


def parameters():
    params = dict(DEFAULTS)
    references = []
    for rule in PlanningRule.objects.filter(active=True).select_related('evidence__article').order_by('pk'):
        if rule.evidence_id and not rule.evidence.approved:
            continue
        rule.full_clean()
        params.update(rule.parameters)
        references.append({'rule': rule.name, 'version': rule.version, 'citation': rule.evidence.article.citation if rule.evidence_id else 'Heurística experimental', 'page': rule.evidence.page if rule.evidence_id else None,'article_version':rule.evidence.article.version if rule.evidence_id else None})
    return params, references


def estimate(topic):
    # Concepts, difficulty, exercises and prior knowledge; never page count alone.
    return max(15, int(math.ceil((20 + topic.get('concepts', 3) * 7 + topic.get('exercises', 0) * 4) * (0.6 + topic.get('difficulty', 3) * .2) * (1 - topic.get('prior', 0) * .1) / 5) * 5))


def completed_progress(proposal):
    progress = {'study': {}, 'review': {}, 'last_study': {}, 'last_review': {}, 'missed_sessions': [], 'weekly':{}}
    events_by_id = {e.pk:e for e in proposal.events.all()}
    done = {(e.start.isoformat(), e.end.isoformat()) for e in proposal.events.filter(status='done')}
    done_times = {(datetime.fromisoformat(a), datetime.fromisoformat(b)) for a,b in done}
    missed = {(e.start.isoformat(), e.end.isoformat()) for e in proposal.events.filter(status='missed')}
    missed_times = {(datetime.fromisoformat(a), datetime.fromisoformat(b)) for a,b in missed}
    for session in proposal.data.get('sessions', []):
        event = events_by_id.get(session.get('event_id'))
        interval = (event.start,event.end) if event else (datetime.fromisoformat(session['start']), datetime.fromisoformat(session['end']))
        activity_day = timezone.localdate(event.start).isoformat() if event else session['start'][:10]
        name, kind = session['topic'], session['kind']
        if interval in missed_times and kind in ('study', 'review'):
            progress['missed_sessions'].append({
                'topic': name, 'kind': kind, 'start': session['start'], 'minutes': session['minutes'],
            })
        if interval not in done_times or kind not in ('study', 'review'):
            continue
        progress[kind][name] = progress[kind].get(name,0)+session['minutes']
        if session.get('week_start'):
            week = progress['weekly'].setdefault(session['week_start'], {'study':{},'review':{}})
            week[kind][name] = week[kind].get(name,0)+session['minutes']
        if kind == 'study':
            progress['last_study'][name] = max(progress['last_study'].get(name,''),activity_day)
        else:
            progress['last_review'][name] = max(progress['last_review'].get(name,''),activity_day)
    # Preserve earlier completed progress when replanning a replacement again.
    previous = proposal.data.get('progress', {})
    for key, previous_week in previous.get('weekly',{}).items():
        week = progress['weekly'].setdefault(key,{'study':{},'review':{}})
        for kind in ('study','review'):
            for name,value in previous_week.get(kind,{}).items():
                week[kind][name] = week[kind].get(name,0)+value
    for kind in ('study','review'):
        for name,value in previous.get(kind,{}).items():
            progress[kind][name] = progress[kind].get(name,0)+value
    for kind in ('last_study', 'last_review'):
        for name,value in previous.get(kind,{}).items():
            progress[kind][name] = max(progress[kind].get(name,''),value)
    seen_missed = {(item['topic'], item['kind'], item['start']) for item in progress['missed_sessions']}
    for item in previous.get('missed_sessions', []):
        key = (item.get('topic'), item.get('kind'), item.get('start'))
        if key not in seen_missed and all(key):
            progress['missed_sessions'].append(item)
            seen_missed.add(key)
    return progress


def _topic_priority(topic, deadline):
    due = topic.get('assessment_deadline') or deadline.isoformat()
    weight = topic.get('assessment_weight', topic.get('relevance', 3))
    return (due, -weight, abs(topic.get('difficulty', 3) - 3), -topic.get('relevance', 3), topic['name'].casefold())


def build_schedule(facts, busy, *, session_minutes=25, daily_limit=180, now=None, params=None, progress=None,
                   prefer_earlier=False, spread_reviews=False, prioritize_assessments=False,
                   prioritize_missed=False, break_duration=None):
    now = now or timezone.now()
    if facts.get('planning_mode') == 'semester':
        from .semester_planning import build_semester
        return build_semester(facts,busy,session_minutes=session_minutes,daily_limit=daily_limit,now=now,params=params,progress=progress,
            prefer_earlier=prefer_earlier,spread_reviews=spread_reviews,prioritize_assessments=prioritize_assessments,
            prioritize_missed=prioritize_missed,break_duration=break_duration)
    params = params or DEFAULTS
    pause_duration = params['break_minutes'] if break_duration is None else break_duration
    start_day = max(date.fromisoformat(facts.get('start_date', timezone.localdate(now).isoformat())), timezone.localdate(now))
    deadline = date.fromisoformat(facts['deadline'])
    if deadline < start_day:
        raise ValidationError('O prazo deve ser posterior ou igual ao início.')
    if (deadline - start_day).days > 180:
        raise ValidationError('Planeje no máximo 180 dias por proposta.')
    topics = facts['topics']
    progress = progress or {}
    names = {t['name'] for t in topics}
    remaining = {t['name']: max(0, estimate(t)-progress.get('study',{}).get(t['name'],0)) for t in topics}
    estimate_total = sum(remaining.values())
    review = {t['name']: max(0,int(math.ceil(estimate(t)*params['review_fraction']/5)*5)-progress.get('review',{}).get(t['name'],0)) for t in topics}
    estimated_remaining = sum(remaining.values())+sum(review.values())
    if facts.get('effort_minutes') and not progress:
        # User-declared total effort, including review. Allocate in five-minute units
        # by existing topic weights; these weights are product heuristics.
        units = int(math.ceil(facts['effort_minutes']/5))
        weights = [estimate(t) for t in topics]
        total_weight = sum(weights)
        allocations = [int(units*w/total_weight) for w in weights]
        for i in range(units-sum(allocations)):
            allocations[i % len(allocations)] += 1
        for topic, allocated in zip(topics, allocations):
            review_units = int(allocated*params['review_fraction']/(1+params['review_fraction']))
            remaining[topic['name']] = (allocated-review_units)*5
            review[topic['name']] = review_units*5
        estimated_remaining = sum(remaining.values())+sum(review.values())
    base_priority = (
        (lambda topic: _topic_priority(topic, deadline)) if prioritize_assessments else
        (lambda topic: -(topic.get('difficulty', 3) * params['difficulty_weight'] + topic.get('relevance', 3) * params['relevance_weight']))
    )
    missed_topics = {item.get('topic') for item in progress.get('missed_sessions', [])} if prioritize_missed else set()
    ordered = sorted(
        topics,
        key=(lambda topic: (topic['name'] not in missed_topics, base_priority(topic)))
            if prioritize_missed else base_priority,
    )
    priority_rank = {topic['name']: len(ordered) - index for index, topic in enumerate(ordered)}
    completed = {name for name,value in remaining.items() if value == 0}
    last_activity = {}
    for kind in ('last_study', 'last_review'):
        for name, last_day in progress.get(kind, {}).items():
            last_activity[name] = max(last_activity.get(name, ''), last_day)
    for name in completed - last_activity.keys():
        last_activity[name] = (start_day - timedelta(days=1)).isoformat()
    sessions, warnings = [], ['Estimativas e prioridades usam heurísticas experimentais; ajuste conforme seu progresso.']
    if any(set(t.get('prerequisites', [])) - names for t in topics):
        warnings.append('Há pré-requisitos ausentes: os conteúdos dependentes não serão agendados.')
    windows = merge_slots([Slot(w['weekday'], time.fromisoformat(w['start']), time.fromisoformat(w['end'])) for w in facts['availability']])
    if prefer_earlier:
        windows.sort(key=lambda window: (window.start.hour >= 22, window.start, window.weekday))
    available_total = 0
    day = start_day
    tz = timezone.get_current_timezone()
    while day <= deadline:
        used = 0
        available_day = 0
        studied_today, reviewed_today = set(), set()
        for window in windows:
            if window.weekday != day.weekday():
                continue
            cursor = max(timezone.make_aware(datetime.combine(day, window.start), tz), now)
            end = timezone.make_aware(datetime.combine(day, window.end), tz)
            if facts.get('deadline_at'):
                end=min(end,datetime.fromisoformat(facts['deadline_at']))
            intervals = [(cursor, end)] if cursor < end else []
            for event_start, event_end in busy:
                pieces = []
                for left, right in intervals:
                    if event_start < right and event_end > left:
                        if left < event_start:
                            pieces.append((left, min(right, event_start)))
                        if event_end < right:
                            pieces.append((max(left, event_end), right))
                    else:
                        pieces.append((left, right))
                intervals = pieces
            available_day += sum(max(0, int((r-l).total_seconds()//60)) for l, r in intervals)
            for left, right in intervals:
                window_limit=daily_limit
                preferred={'morning':(5,12),'afternoon':(12,18),'evening':(18,24)}.get(facts.get('preferred_shift'))
                if preferred and not preferred[0]<=window.start.hour<preferred[1]:
                    reserved_later=0
                    for later in windows:
                        if later.weekday!=day.weekday() or later.start<=window.start or not preferred[0]<=later.start.hour<preferred[1]: continue
                        l=timezone.make_aware(datetime.combine(day,later.start),tz); r=timezone.make_aware(datetime.combine(day,later.end),tz)
                        minutes=int((r-l).total_seconds()//60)
                        for a,b in busy:
                            minutes-=max(0,int((min(r,b)-max(l,a)).total_seconds()//60))
                        reserved_later+=max(0,minutes)
                    window_limit=max(0,daily_limit-min(daily_limit,reserved_later))
                cursor = left.replace(second=0, microsecond=0)
                if cursor < left:
                    cursor += timedelta(minutes=1)
                while used < window_limit and cursor < right and len(sessions) < 500:
                    urgent_deadline = (deadline - day).days <= 1
                    study_candidates = [
                        topic for topic in ordered
                        if remaining[topic['name']] > 0
                        and set(topic.get('prerequisites', [])) <= completed
                        and (not spread_reviews or urgent_deadline or topic['name'] not in studied_today)
                    ]
                    review_candidates = [
                        topic for topic in ordered
                        if review[topic['name']] > 0
                        and topic['name'] in completed
                        and last_activity.get(topic['name'], '9999') < day.isoformat()
                        and (not spread_reviews or topic['name'] not in reviewed_today)
                    ]
                    if spread_reviews:
                        if urgent_deadline and study_candidates:
                            eligible, kind = study_candidates, 'study'
                        else:
                            eligible, kind = (review_candidates, 'review') if review_candidates else (study_candidates, 'study')
                    else:
                        eligible, kind = (study_candidates, 'study') if study_candidates else (review_candidates, 'review')
                    if not eligible:
                        break
                    topic = eligible[0]
                    pool = remaining if kind == 'study' else review
                    duration = min(session_minutes, pool[topic['name']], int((right-cursor).total_seconds()//60), window_limit-used)
                    if duration < 5:
                        break
                    finish = cursor + timedelta(minutes=duration)
                    priority = priority_rank[topic['name']] if prioritize_assessments else round(
                        topic.get('difficulty', 3) * params['difficulty_weight'] +
                        topic.get('relevance', 3) * params['relevance_weight'], 2,
                    )
                    sessions.append({
                        'topic': topic['name'], 'kind': kind, 'priority': priority,
                        'start': cursor.isoformat(), 'end': finish.isoformat(), 'minutes': duration,
                    })
                    pool[topic['name']] -= duration
                    used += duration
                    last_activity[topic['name']] = day.isoformat()
                    if kind == 'study':
                        studied_today.add(topic['name'])
                    else:
                        reviewed_today.add(topic['name'])
                    if remaining[topic['name']] == 0:
                        completed.add(topic['name'])
                    cursor = finish + timedelta(minutes=pause_duration)
        available_total += min(daily_limit, available_day)
        day += timedelta(days=1)
    unscheduled = sum(remaining.values()) + sum(review.values())
    if unscheduled:
        warnings.append(f'Tempo insuficiente ou dependências pendentes: {unscheduled} minutos estimados não foram agendados. Priorize os conteúdos mais relevantes ou amplie a disponibilidade.')
    return {
        'sessions': sessions,
        'estimated_minutes': estimated_remaining,
        'scheduled_minutes': sum(s['minutes'] for s in sessions if s['kind'] in ('study', 'review')),
        'available_minutes': available_total,
        'unscheduled_minutes': unscheduled,
        'warnings': warnings,
        'topics': topics,
        'facts': facts,
        'parameters': params,
        'progress': progress,
        'start_date': start_day.isoformat(),
        'prefer_earlier': prefer_earlier,
        'spread_reviews': spread_reviews,
        'prioritize_assessments': prioritize_assessments,
        'prioritize_missed': prioritize_missed,
        'pause_duration_minutes': pause_duration,
        'algorithm': 'eleva-heuristic-v1',
    }


def validate_schedule_intervals(sessions, busy, *, now=None):
    intervals = sorted((datetime.fromisoformat(session['start']), datetime.fromisoformat(session['end']))
                       for session in sessions)
    last_end = None
    for start, end in intervals:
        if (start >= end or (now is not None and start <= now)
                or (last_end is not None and start < last_end)
                or any(busy_start < end and busy_end > start for busy_start, busy_end in busy)):
            raise ValidationError('Há um conflito de horários no planejamento. Gere uma nova prévia.')
        last_end = end


def busy_times(user, *, exclude_ids=()):
    result=list(Event.objects.filter(user=user, end__gt=timezone.now()).exclude(pk__in=exclude_ids).values_list('start', 'end'))
    from .orchestrator import text_facts
    for subject in Subject.objects.filter(user=user).exclude(schedule=''):
        try:
            windows=text_facts(subject.schedule).get('availability',[])
        except ValidationError:
            windows=[]
        for offset in range(181):
            day=timezone.localdate()+timedelta(days=offset)
            for window in windows:
                if window['weekday']==day.weekday():
                    result.append((timezone.make_aware(datetime.combine(day,time.fromisoformat(window['start']))),timezone.make_aware(datetime.combine(day,time.fromisoformat(window['end'])))))
    return result
