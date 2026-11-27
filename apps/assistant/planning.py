"""Deterministic, experimental scheduling heuristics. No LLM dependency."""
from datetime import date, datetime, timedelta, time
import math

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import StudentProfile
from apps.academics.models import Subject
from apps.calendar_app.models import Event
from apps.planner.availability import Slot, merge_slots
from apps.planner.models import AvailabilityWindow
from .models import PlanningRule

DEFAULTS = {'difficulty_weight': 1, 'relevance_weight': 2, 'review_fraction': .2, 'break_minutes': 5}


def validate_facts(data):
    if not isinstance(data, dict):
        raise ValidationError('Informe os dados do planejamento como um objeto.')
    result = {}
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
    chunks = list(DocumentChunk.objects.filter(document__conversation=conversation, document__status__in=['ready','partial']).select_related('document').order_by('pk')[:10000])
    chunk_terms={c.pk:tokenize(c.text) for c in chunks}
    enriched = []
    for topic in topics:
        candidate = dict(topic)
        terms = tokenize(topic['name'])
        relevant = [c for c in chunks if terms & chunk_terms[c.pk]]
        if relevant:
            text = ' '.join(c.text for c in relevant)
            import re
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
                'sources': list(dict.fromkeys(c.document.name for c in relevant)), 'limited_sample': len(chunks)==10000,
                'method': 'Sinais locais experimentais; conceitos e exercícios precisam de revisão.'}
        enriched.append(candidate)
    return enriched


def profile_facts(user, conversation):
    profile = StudentProfile.objects.filter(user=user).first()
    facts = dict(conversation.context)
    if facts.get('deadline') and date.fromisoformat(facts['deadline'])<timezone.localdate():
        facts.pop('deadline',None); facts.pop('deadline_at',None)
    if not facts.get('objective') and profile and profile.study_goal:
        facts['objective'] = profile.study_goal
    if 'availability' not in facts:
        facts['availability'] = [{'weekday': w.weekday, 'start': w.start_time.isoformat(), 'end': w.end_time.isoformat()} for w in AvailabilityWindow.objects.filter(user=user)]
    if not facts.get('topics'):
        facts['topics'] = [{'name': s.name, 'difficulty': s.difficulty, 'relevance': 3, 'prior': 0, 'concepts': 3, 'exercises': 0, 'prerequisites': [],'provided_fields':['difficulty']} for s in Subject.objects.filter(user=user)[:50]]
    if profile:
        facts['preferred_shift']=profile.peak_shift
    if facts.get('objective'):
        from .intents import normalize
        objective=normalize(facts['objective'])
        exams=[]
        for event in Event.objects.filter(user=user,category='exam',start__gt=timezone.now()).select_related('subject')[:100]:
            topic=normalize(event.subject.name) if event.subject_id else normalize(event.title)
            if topic and topic in objective:
                exams.append(event)
        if len(exams)==1 and (not facts.get('deadline') or timezone.localdate(exams[0].start)<=date.fromisoformat(facts['deadline'])):
            facts['deadline']=timezone.localdate(exams[0].start).isoformat()
            facts['deadline_at']=exams[0].start.isoformat()
            facts['deadline_source']={'event_id':exams[0].pk,'title':exams[0].title}
    return facts, profile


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
    progress = {'study': {}, 'review': {}, 'last_study': {}}
    done = {(e.start.isoformat(), e.end.isoformat()) for e in proposal.events.filter(status='done')}
    # Compare datetimes across UTC/local offset representations.
    done_times = {(datetime.fromisoformat(a), datetime.fromisoformat(b)) for a,b in done}
    for session in proposal.data.get('sessions', []):
        if (datetime.fromisoformat(session['start']),datetime.fromisoformat(session['end'])) not in done_times:
            continue
        name, kind = session['topic'], session['kind']
        progress[kind][name] = progress[kind].get(name,0)+session['minutes']
        if kind == 'study':
            progress['last_study'][name] = max(progress['last_study'].get(name,''),session['start'][:10])
    # Preserve earlier completed progress when replanning a replacement again.
    previous = proposal.data.get('progress', {})
    for kind in ('study','review'):
        for name,value in previous.get(kind,{}).items():
            progress[kind][name] = progress[kind].get(name,0)+value
    for name,value in previous.get('last_study',{}).items():
        progress['last_study'][name] = max(progress['last_study'].get(name,''),value)
    return progress


def build_schedule(facts, busy, *, session_minutes=25, daily_limit=180, now=None, params=None, progress=None):
    now = now or timezone.now()
    params = params or DEFAULTS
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
    ordered = sorted(topics, key=lambda t: -(t.get('difficulty', 3) * params['difficulty_weight'] + t.get('relevance', 3) * params['relevance_weight']))
    completed = {name for name,value in remaining.items() if value == 0}
    sessions, warnings = [], ['Estimativas e prioridades usam heurísticas experimentais; ajuste conforme seu progresso.']
    if any(set(t.get('prerequisites', [])) - names for t in topics):
        warnings.append('Há pré-requisitos ausentes: os conteúdos dependentes não serão agendados.')
    windows = merge_slots([Slot(w['weekday'], time.fromisoformat(w['start']), time.fromisoformat(w['end'])) for w in facts['availability']])
    available_total = 0
    day = start_day
    tz = timezone.get_current_timezone()
    while day <= deadline:
        used = 0
        available_day = 0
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
                    eligible = [t for t in ordered if remaining[t['name']] > 0 and set(t.get('prerequisites', [])) <= completed]
                    kind = 'study'
                    if not eligible:
                        # Revisit on a later day, never immediately after first exposure.
                        eligible = [t for t in ordered if review[t['name']] > 0 and t['name'] in completed and (any(s['topic'] == t['name'] and s['start'][:10] < day.isoformat() for s in sessions) or progress.get('last_study',{}).get(t['name'],'9999') < day.isoformat())]
                        kind = 'review'
                    if not eligible:
                        break
                    topic = eligible[0]
                    pool = remaining if kind == 'study' else review
                    duration = min(session_minutes, pool[topic['name']], int((right-cursor).total_seconds()//60), window_limit-used)
                    if duration < 5:
                        break
                    finish = cursor + timedelta(minutes=duration)
                    sessions.append({'topic': topic['name'], 'kind': kind, 'priority': round(topic.get('difficulty', 3)*params['difficulty_weight']+topic.get('relevance', 3)*params['relevance_weight'], 2), 'start': cursor.isoformat(), 'end': finish.isoformat(), 'minutes': duration})
                    pool[topic['name']] -= duration
                    used += duration
                    if remaining[topic['name']] == 0:
                        completed.add(topic['name'])
                    cursor = finish + timedelta(minutes=params['break_minutes'])
        available_total += min(daily_limit, available_day)
        day += timedelta(days=1)
    unscheduled = sum(remaining.values()) + sum(review.values())
    if unscheduled:
        warnings.append(f'Tempo insuficiente ou dependências pendentes: {unscheduled} minutos estimados não foram agendados. Priorize os conteúdos mais relevantes ou amplie a disponibilidade.')
    return {'sessions': sessions, 'estimated_minutes': estimated_remaining, 'scheduled_minutes': sum(s['minutes'] for s in sessions), 'available_minutes': available_total, 'unscheduled_minutes': unscheduled, 'warnings': warnings, 'topics': topics, 'facts': facts, 'parameters': params, 'progress': progress, 'algorithm': 'eleva-heuristic-v1'}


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
