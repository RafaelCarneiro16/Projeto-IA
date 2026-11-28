"""Select local components first, use generative AI only when necessary."""
from datetime import timedelta
import re
import time
from django.conf import settings

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .documents import process_document, retrieve
from .intents import classify, normalize, OUTSIDE
from .limits import LimitReached
from .models import AgentPolicy, Interaction, Message, PlanProposal
from .planning import (
    EXPLICIT_BREAK_MINUTES, profile_facts, profile_scientific_rules, scientific_session_minutes, apply_scientific_adaptations,
    validate_facts, parameters, build_schedule, busy_times, completed_progress, enrich_from_materials,
)
from .providers import complete, ProviderUnavailable, input_bound
from .monitoring import track


def text_facts(text, context=None):
    """Conservative local extraction; never guess a date or a time window."""
    data = {}
    value=normalize(text)
    context=context or {}
    iso = re.search(r'\b(20\d{2}-\d{2}-\d{2})\b', text)
    brazilian = re.search(r'\b(\d{2})/(\d{2})/(20\d{2})\b', text)
    if iso:
        data['deadline'] = iso.group(1)
    elif brazilian:
        data['deadline'] = f'{brazilian[3]}-{brazilian[2]}-{brazilian[1]}'
    objective = re.search(r'(?:objetivo|meta)\s*:\s*([^\n;]+)', text, re.I)
    if objective:
        data['objective'] = objective[1].strip()
    elif re.search(r'\b(quero|preciso|meu objetivo e)\s+(aprender|passar|preparar|estudar)',value):
        match=re.search(r'(?:quero|preciso|meu objetivo [eé])\s+([^.;\n]+?)(?=\s+(?:ate|até|posso estudar|tenho disponibilidade)|[.;\n]|$)',text,re.I)
        if match: data['objective']=match[1].strip()[:500]
    elif re.search(r'\b(tenho|terei)\s+(?:uma\s+)?prova\s+de\s+',value):
        match=re.search(r'prova\s+de\s+([^.;\n]+?)(?=\s+(?:em|no dia|dia|amanh)|[.;\n]|$)',text,re.I)
        if match: data['objective']='Preparar para prova de '+match[1].strip()
    topics = re.search(r'(?:conte[uú]dos|t[oó]picos|disciplinas)\s*:\s*([^\n;]+)', text, re.I)
    if topics:
        data['topics'] = [t.strip() for t in topics[1].split(',') if t.strip()]
    elif not context.get('topics'):
        match=re.search(r'(?:estudar|aprender|revisar|prova de)\s+([^.;\n]+?)(?=\s+(?:ate|até|em \d|no dia|dia \d|para a prova|das \d)|[.;\n]|$)',text,re.I)
        if match and len(match[1])<=200:
            data['topics']=[p.strip() for p in re.split(r',|\s+e\s+',match[1]) if p.strip()]
    if not data.get('deadline'):
        explicit_deadline=bool(re.search(r'\b(ate|prazo|prova|avaliacao|entrega)\b',value)) or context.get('_pending_fields')==['deadline']
        if explicit_deadline:
            relative=re.search(r'(?:daqui a|em)\s+(\d{1,3})\s+dias?',value)
            if relative: data['deadline']=(timezone.localdate()+timedelta(days=int(relative[1]))).isoformat()
            elif 'amanha' in value: data['deadline']=(timezone.localdate()+timedelta(days=1)).isoformat()
    days = {'segunda': 0, 'terca': 1, 'quarta': 2, 'quinta': 3, 'sexta': 4, 'sabado': 5, 'domingo': 6}
    windows = []
    time_pair=re.compile(r'\b(\d{1,2})(?:(?::|h)(\d{2}))?h?\s*(?:a|as|ate|-)\s*(\d{1,2})(?:(?::|h)(\d{2}))?h?\b')
    segments=re.split(r'[.;\n]',value)
    for segment in segments:
        day_match=re.search(r'\b(segunda|terca|quarta|quinta|sexta|sabado|domingo)',segment)
        match=time_pair.search(segment[day_match.start():]) if day_match else None
        selected=[day for day in days if re.search(r'\b'+day+r'(?:-feira)?s?\b',segment)]
        if match and selected:
            first,last=int(match[1]),int(match[3])
            if 'segunda a sexta' in segment or 'segunda ate sexta' in segment: selected=list(days)[:5]
            for day in selected:
                windows.append({'weekday':days[day],'start':f'{first:02d}:{match[2] or "00"}','end':f'{last:02d}:{match[4] or "00"}'})
    if windows:
        data['availability'] = windows
    pending=context.get('_pending_fields',[])
    if len(pending)==1 and not data:
        if pending[0]=='objective' and len(text.strip())<=500: data['objective']=text.strip()
        if pending[0]=='topics' and len(text.strip())<=500: data['topics']=[p.strip() for p in re.split(r',|\n',text) if p.strip()]
    return validate_facts(data)


def plan_response(interaction, conversation, *, replan=False):
    user = conversation.user
    facts, profile = profile_facts(user, conversation)
    missing = [key for key in ('objective', 'deadline', 'availability', 'topics') if not facts.get(key)]
    if missing:
        conversation.context={**conversation.context,'_pending_fields':missing,'_planning_requested':True}
        conversation.save(update_fields=['context','updated_at'])
        labels = {'objective': 'seu objetivo', 'deadline': 'o prazo (AAAA-MM-DD)', 'availability': 'os dias e horários em que pode estudar', 'topics': 'os conteúdos que precisa estudar'}
        return {'text': 'Para preparar um planejamento, preciso de ' + ', '.join(labels[k] for k in missing) + '. Você pode completar sua rotina ou responder aqui. Sem horários disponíveis, posso oferecer orientações gerais, mas não agendar sessões.',
            'kind': 'questions', 'missing': missing, 'actions': ['profile', 'answer', 'general'], 'facts': facts}
    params, references = parameters()
    conversation.context.pop('_pending_fields',None)
    conversation.context['_planning_requested']=True
    conversation.save(update_fields=['context','updated_at'])
    facts['topics'] = enrich_from_materials(conversation, facts['topics'])
    if any(t.get('material_signals') for t in facts['topics']):
        interaction.components.append('material_analysis')
    study_answers, scientific_rules = profile_scientific_rules(user)
    prefer_earlier = any(rule['action']['tipo'] == 'evitar_faixa_horaria' for rule in scientific_rules)
    spread_reviews = any(rule['action']['tipo'] == 'distribuir_revisoes' for rule in scientific_rules)
    prioritize_assessments = any(rule['action']['tipo'] == 'ordenar_prioridade' for rule in scientific_rules)
    prioritize_missed = any(rule['action']['tipo'] == 'replanejar_falha' for rule in scientific_rules)
    break_duration = EXPLICIT_BREAK_MINUTES if any(rule['action']['tipo'] == 'inserir_pausa' for rule in scientific_rules) else None
    previous = conversation.proposals.filter(status='confirmed').order_by('-created_at').first() if replan else None
    exclude = list(previous.events.filter(status='planned', start__gt=timezone.now()).values_list('pk', flat=True)) if previous else []
    data = build_schedule(
        facts, busy_times(user, exclude_ids=exclude),
        session_minutes=scientific_session_minutes(profile.preferred_study_minutes if profile else 25, study_answers, scientific_rules),
        daily_limit=profile.max_daily_study_minutes if profile else 180, params=params,
        progress=completed_progress(previous) if previous else None, prefer_earlier=prefer_earlier,
        spread_reviews=spread_reviews, prioritize_assessments=prioritize_assessments,
        prioritize_missed=prioritize_missed, break_duration=break_duration,
    )
    data['scientific_rule_ids'] = [rule['id'] for rule in scientific_rules]
    data['scientific_adaptations'] = apply_scientific_adaptations(data, scientific_rules)
    data['references'] = references
    if not any(reference.get('page') for reference in references):
        if data['scientific_adaptations']:
            data['warnings'].append('O plano combina adaptações científicas citadas com estimativas e parâmetros ainda experimentais.')
        else:
            data['warnings'].append('Esta proposta usa heurísticas provisórias; nenhuma regra científica validada correspondeu às respostas disponíveis.')
    if any(t.get('material_signals',{}).get('limited_sample') for t in facts['topics']):
        data['warnings'].append('A análise de esforço usou uma amostra limitada dos materiais. Revise a cobertura antes de confirmar.')
    data['replaces'] = str(previous.pk) if previous else None
    if replan:
        data['warnings'].append('Ao confirmar, as sessões futuras não concluídas deste plano serão substituídas. Sessões cumpridas ou passadas serão preservadas.')
    conversation.proposals.filter(status='pending').update(status='replaced')
    proposal = PlanProposal.objects.create(conversation=conversation, objective=facts['objective'], data=data, replaces=previous)
    return {'kind': 'proposal', 'text': 'Preparei uma prévia. Confira os conteúdos, estimativas e horários antes de confirmar.',
        'proposal_id': str(proposal.pk), 'proposal': data, 'objective': proposal.objective, 'status': proposal.status}


def answer(interaction):
    message = interaction.message
    conversation = message.conversation
    text = message.text
    components = ['scope']
    with track(interaction,'scope'):
        intent = classify(text, conversation.context)
    requested = message.payload.get('action', '')
    if requested in ('planning', 'replan') and intent not in ('blocked', 'outside'):
        intent = requested
    interaction.intent = intent
    interaction.scope = 'blocked' if intent in ('blocked', 'outside') else 'academic' if intent != 'uncertain' else 'uncertain'
    interaction.save(update_fields=['intent', 'scope'])
    if intent in ('blocked', 'outside'):
        interaction.reason = 'scope' if intent == 'outside' else 'instruction_manipulation'
        interaction.status = 'blocked'
        return {'text': OUTSIDE, 'kind': 'blocked'}, components
    if intent == 'greeting':
        return {'text': 'Olá! Posso ajudar a estudar, analisar PDFs e preparar um plano que respeite sua disponibilidade. Qual é seu objetivo?', 'kind': 'message'}, components
    if requested == 'general':
        return {'text': 'Liste os conteúdos e priorize os mais importantes ou difíceis. Alterne estudo com questões e reveja o que errou. Ajuste a carga ao tempo que você pode dedicar. Sem sua disponibilidade, não vou sugerir horários específicos. Estas são orientações gerais, sem fundamentação em artigos cadastrados nesta instalação.', 'kind': 'message'}, components
    components.append('context')
    with track(interaction,'context'):
        facts = text_facts(text,conversation.context)
        facts.update(validate_facts(message.payload.get('facts', {})))
    if facts:
        conversation.context = {**conversation.context, **facts}
        conversation.save(update_fields=['context', 'updated_at'])
    if facts and (intent in ('followup', 'uncertain') or conversation.context.get('_planning_requested')):
        intent = 'planning'
        interaction.intent = intent
        interaction.save(update_fields=['intent'])
    if intent in ('planning', 'replan'):
        components.append('planning')
        if not facts and not requested and ((settings.AGENT_PROVIDER=='openai' and settings.AGENT_EXTERNAL_CALLS_ENABLED) or settings.AGENT_PROVIDER=='mock'):
            from .facts import suggest_facts
            with track(interaction,'interpretation'):
                suggestions=suggest_facts(interaction,text)
            if suggestions:
                return {'kind':'fact_suggestions','text':'Interpretei estas informações como uma proposta. Confira antes de usar; nenhuma atividade foi criada.','facts':suggestions},components+['interpretation']
        with track(interaction,'planning'):
            return plan_response(interaction, conversation, replan=intent == 'replan'), components
    if intent == 'uncertain':
        components.append('classification')
        try:
            with track(interaction,'classification'):
                scope = complete(interaction, 'classification', {'message': text, 'recent': list(conversation.messages.exclude(pk=message.pk).order_by('-created_at').values('role', 'text')[:3])}, classification=True)
        except ProviderUnavailable:
            return {'kind': 'questions', 'text': 'Como essa pergunta se relaciona com seu estudo ou objetivo acadêmico? Posso ajudar com conteúdos, materiais e planejamento.'}, components
        if scope['scope'] == 'outside':
            interaction.status, interaction.reason = 'blocked', 'scope'
            return {'kind': 'blocked', 'text': OUTSIDE}, components
    policy = AgentPolicy.current()
    components.append('retrieval')
    with track(interaction,'retrieval'):
        sources = retrieve(conversation, text)
    if sources and (intent=='documents' or not settings.AGENT_EXTERNAL_CALLS_ENABLED and settings.AGENT_PROVIDER!='mock'):
        return {'text': 'Recuperei estes trechos dos materiais disponíveis por busca local. As fontes e páginas estão abaixo; a seleção não representa cobertura integral do documento. Para montar um plano, confira os tópicos candidatos e informe objetivo e prazo.', 'kind': 'sources', 'sources': sources}, components
    if not settings.AGENT_EXTERNAL_CALLS_ENABLED and settings.AGENT_PROVIDER!='mock' and re.search(r'\b(enem|vestibular|concurso|edital)\b',normalize(text)):
        return {'kind':'message','text':'Posso organizar sua preparação com objetivos, conteúdos, questões e revisões. Para confirmar datas, regras e disciplinas cobradas, envie o edital ou programa oficial. Sem essa fonte, não vou apresentar essas informações como verificadas. Use o painel de planejamento para informar seu objetivo e sua disponibilidade.'},components
    context = {'message': text, 'recent': list(conversation.messages.exclude(pk=message.pk).order_by('-created_at').values('role', 'text')[:6]),
               'sources': sources, 'official_information': 'Somente informações presentes nas fontes anexadas podem ser tratadas como verificadas.'}
    import json
    while len(json.dumps(context, ensure_ascii=False))>policy.context_chars or input_bound(context)>policy.input_tokens:
        if context['recent']:
            context['recent'].pop()
        elif context['sources']:
            context['sources'].pop()
        else:
            break
    components.append('generation')
    with track(interaction,'generation'):
        result = complete(interaction, 'generation', context)
    return {'kind': 'message', 'text': result['text'], 'sources': context['sources']}, components


def run_interaction(interaction_id):
    start = time.monotonic()
    with transaction.atomic():
        interaction = Interaction.objects.select_for_update().select_related('message__conversation__user').get(pk=interaction_id)
        if interaction.status != 'queued':
            return
        interaction.status, interaction.started_at = 'processing', timezone.now()
        interaction.save(update_fields=['status', 'started_at'])
    components = []
    try:
        intent = classify(interaction.message.text, interaction.message.conversation.context)
        if intent not in ('blocked', 'outside'):
            for document in interaction.message.documents.all():
                components.append('documents')
                with track(interaction,'documents'):
                    process_document(document)
        response, selected = answer(interaction)
        components += selected
        if interaction.status != 'blocked':
            interaction.status = 'succeeded'
    except LimitReached as exc:
        interaction.status, interaction.reason = 'limited', 'consumption_limit'
        response = {'kind': 'limit', 'text': str(exc)}
    except ProviderUnavailable as exc:
        interaction.status, interaction.reason = 'unavailable', exc.code
        response = {'kind': 'unavailable', 'text': str(exc)}
    except ValidationError as exc:
        interaction.status, interaction.reason = 'failed', 'invalid_planning_data'
        response = {'kind': 'error', 'text': ' '.join(exc.messages)}
    except Exception:
        interaction.status, interaction.reason = 'failed', 'internal_error'
        response = {'kind': 'error', 'text': 'Não foi possível concluir esta interação. Tente novamente ou consulte a administração.'}
    response['documents'] = [{'id': str(d.pk), 'name': d.name, 'status': d.status, 'pages': d.pages, 'warning': d.warning, 'analysis': d.analysis} for d in interaction.message.documents.all()]
    with transaction.atomic():
        Message.objects.create(conversation=interaction.message.conversation, role='assistant', text=response['text'], payload=response)
        interaction.components = list(dict.fromkeys(components + interaction.components + list(interaction.steps.values_list('component',flat=True))))
        interaction.duration_ms = int((time.monotonic() - start) * 1000)
        interaction.finished_at = timezone.now()
        interaction.save(update_fields=['status', 'reason', 'components', 'duration_ms', 'finished_at'])
