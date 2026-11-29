import json
from datetime import timedelta
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST, require_safe

from .actions import cancel_proposal, confirm_proposal
from .documents import attach_files, validate_uploads
from .models import AgentAudit, AgentPolicy, Conversation, Document, Interaction, Message, PlanProposal, UserQuota
from .orchestrator import run_interaction,initial_greeting
from .planning import validate_facts


@never_cache
@require_safe
def index(request):
    return render(request, "assistant/index.html", {'provider': settings.AGENT_PROVIDER, 'external_enabled': settings.AGENT_EXTERNAL_CALLS_ENABLED, 'entry': 'routine' if request.GET.get('entry') == 'routine' else ''})


def json_error(text, status=400):
    return JsonResponse({'detail': text}, status=status)


@login_required
@require_POST
def render_receipt(request,interaction_id):
    interaction=get_object_or_404(Interaction,pk=interaction_id,message__conversation__user=request.user,message__conversation__deleted_at__isnull=True)
    from .diagnostics import record
    if hasattr(interaction,'evidence') and any(stage['stage']=='browser_render' for stage in interaction.evidence.stages):
        return JsonResponse({'ok':True})
    if not interaction.message.conversation.messages.filter(role='assistant',payload___interaction_id=str(interaction.pk)).exists():
        return json_error('Resposta ainda não disponível.',409)
    record(interaction,'browser_render',{'receipt':True,'limitation':'Recebimento pelo cliente; não comprova inspeção visual nem compreensão pelo usuário.'})
    return JsonResponse({'ok':True})


@never_cache
@login_required(redirect_field_name=None)
@require_POST
@sensitive_post_parameters('message', 'facts')
def start_conversation(request):
    try:
        raw = json.loads(request.body) if request.content_type == 'application/json' else request.POST
        text = raw.get('message', '')
        if not isinstance(text, str) or len(text) > 8000:
            raise ValidationError('Use uma mensagem de até 8000 caracteres.')
        uploads = request.FILES.getlist('files')
        if not text.strip() and not uploads:
            raise ValidationError('Escreva uma mensagem ou envie um PDF.')
        facts = raw.get('facts', {})
        if isinstance(facts, str):
            facts = json.loads(facts)
        facts = validate_facts(facts)
        reference=raw.get('proposal_ref')
        if isinstance(reference,str):reference=json.loads(reference)
        if reference is not None:
            if not isinstance(reference,dict) or set(reference)!={'id','version','type'} or reference['type'] not in ('plan','calendar') or type(reference['version']) is not int or reference['version']<1:
                raise ValidationError('Confira a proposta atual antes de confirmar.')
            reference={**reference,'id':str(uuid.UUID(reference['id']))}
        action = raw.get('action', '')
        if action not in ('', 'planning', 'general', 'replan', 'skip_profile', 'routine_start'):
            raise ValidationError('Ação desconhecida.')
        key = uuid.UUID(raw.get('request_key', ''))
        conversation_id = uuid.UUID(raw['conversation_id']) if raw.get('conversation_id') else None
        policy = AgentPolicy.current()
        validate_uploads(uploads, policy)
        with transaction.atomic():
            policy = AgentPolicy.objects.select_for_update().get(pk=1)
            if conversation_id:
                conversation = get_object_or_404(Conversation.objects.select_for_update(), pk=conversation_id, user=request.user, deleted_at__isnull=True)
            else:
                existing = Message.objects.filter(conversation__user=request.user, request_key=key).first()
                conversation = get_object_or_404(Conversation.objects.select_for_update(), pk=existing.conversation_id, user=request.user, deleted_at__isnull=True) if existing else None
            if conversation:
                duplicate = conversation.messages.filter(request_key=key).first()
                if duplicate:
                    return JsonResponse({'conversation_id': str(conversation.pk), 'interaction_id': str(duplicate.interaction.pk)}, status=200)
            recent = Interaction.objects.filter(message__conversation__user=request.user, created_at__gte=timezone.now()-timedelta(minutes=1)).count()
            if recent >= policy.messages_per_minute:
                return json_error('Muitas mensagens. Aguarde um minuto.', 429)
            quota = UserQuota.objects.filter(user=request.user).first()
            if quota and quota.disabled:
                return json_error('O assistente está suspenso para esta conta.', 403)
            if conversation and conversation.messages.filter(interaction__status__in=['queued', 'processing']).exists():
                return json_error('Aguarde a conclusão da mensagem anterior.', 409)
            stored = Document.objects.filter(conversation__user=request.user).aggregate(total=Sum('size_bytes'))['total'] or 0
            if stored + sum(upload.size for upload in uploads) > policy.storage_mb_per_user * 1024 * 1024:
                return json_error('O limite de armazenamento de documentos desta conta foi atingido.', 413)
            if not conversation:
                conversation = Conversation.objects.create(user=request.user, title=text.strip()[:120] or 'Análise de PDFs')
            card_reference=raw.get('card_ref')
            if card_reference:
                from .conversation_flow import answer
                if isinstance(card_reference,str):card_reference=json.loads(card_reference)
                value=raw.get('card_value')
                if isinstance(value,str):value=json.loads(value)
                card_facts=answer(conversation,card_reference,value)
                facts={**facts,**card_facts}
                if conversation.context.get('_flow',{}).get('card',{}).get('scope'):
                    conversation.context['_scope_confirmed']=True
                    conversation.save(update_fields=['context','updated_at'])
            message = Message.objects.create(conversation=conversation, role='user', text=text.strip() or 'Analisar os documentos enviados', payload={'action': action, 'facts': facts, 'proposal_ref':reference,'card_ref':card_reference}, request_key=key)
            attach_files(message, uploads)
            local_started=timezone.now() if action in ('routine_start','skip_profile') else None
            interaction = Interaction.objects.create(message=message,status='processing' if local_started else 'queued',started_at=local_started,heartbeat_at=local_started)
            conversation.save(update_fields=['updated_at'])
        if action == 'routine_start':
            conversation.title='Organizar minha rotina'
            conversation.context={**conversation.context,'_entry':'routine','_dialogue':{'memory':'Declarado: deseja organizar sua rotina; dias e horários ainda não informados.','questions':[]}}
            conversation.save(update_fields=['title','context','updated_at'])
            text='Vamos organizar sua rotina. Conte como são seus dias: trabalho, aulas, deslocamentos, intervalos e descanso. Pode escrever do seu jeito; vou perguntar apenas pelo que faltar e mostrar uma proposta antes de salvar.'
            Message.objects.create(conversation=conversation,role='assistant',text=text,payload={'kind':'message','text':text})
            interaction.status='succeeded';interaction.finished_at=timezone.now();interaction.save(update_fields=['status','finished_at'])
        elif action == 'skip_profile':
            conversation.context = {**conversation.context, '_profile_notice_shown': True, '_profile_skipped': True}
            conversation.save(update_fields=['context', 'updated_at'])
            pending=conversation.context.get('_dialogue',{}).get('questions') or []
            card=conversation.context.get('_flow',{}).get('card')
            reply={'kind':'questions' if pending or card else 'message',
                'text':(' '.join(pending) if pending else card['prompt'] if card else 'Qual é o próximo passo que você quer trabalhar'+(' em '+conversation.context['objective'] if conversation.context.get('objective') else '')+'?')}
            if conversation.context.get('_planning_requested') and (not conversation.documents.exists() or conversation.context.get('_scope_confirmed')):
                from .orchestrator import plan_response
                from .conversation_flow import decorate
                reply=decorate(conversation,plan_response(interaction,conversation))
            if card:reply['interaction_card']=card
            Message.objects.create(conversation=conversation, role='assistant', text=reply['text'], payload=reply)
            interaction.status = 'succeeded'
            interaction.finished_at = timezone.now()
            interaction.save(update_fields=['status', 'finished_at'])
        elif not uploads and (initial_greeting(message) or not (settings.AGENT_PROVIDER == 'openai' and settings.AGENT_EXTERNAL_CALLS_ENABLED and getattr(settings, 'AGENT_HYBRID_DIALOGUE_ENABLED', True))):
            run_interaction(interaction.pk)
        return JsonResponse({'conversation_id': str(conversation.pk), 'interaction_id': str(interaction.pk)}, status=202)
    except (ValueError, TypeError, AttributeError):
        return json_error('Pedido inválido. Atualize a página e tente novamente.')
    except ValidationError as exc:
        return json_error(' '.join(exc.messages))


@never_cache
@login_required(redirect_field_name=None)
@require_safe
def conversations(request):
    policy = AgentPolicy.current()
    return JsonResponse({'conversations': [{'id': str(c.pk), 'title': c.title} for c in Conversation.objects.filter(user=request.user, deleted_at__isnull=True)[:50]],
        'limits': {'files': policy.files_per_message, 'file_mb': policy.file_mb}, 'provider': settings.AGENT_PROVIDER})


@never_cache
@login_required(redirect_field_name=None)
@require_safe
def history(request, conversation_id):
    conversation = get_object_or_404(Conversation, pk=conversation_id, user=request.user, deleted_at__isnull=True)
    # Materialize pending jobs before reading messages. A completion atomically
    # publishes the reply and its terminal status; a stale pending entry merely
    # causes one extra poll, while the reverse ordering can hide a saved reply.
    interactions = list(Interaction.objects.filter(message__conversation=conversation, status__in=['queued', 'processing']))
    messages = list(conversation.messages.order_by('-created_at').prefetch_related('documents')[:200])
    proposal_statuses = {str(pk): status for pk,status in conversation.proposals.values_list('pk','status')}
    proposal_statuses.update({str(pk): status for pk,status in conversation.calendar_proposals.values_list('pk','status')})
    from .calendar_actions import pending_reference
    return JsonResponse({'messages': [{'id': str(m.pk), 'role': m.role, 'text': m.text, 'payload': m.payload,
        'documents': [{'id': str(d.pk), 'name': d.name, 'status': d.status,'pages':d.pages,'progress':d.progress,'phase':d.phase,'warning':d.warning} for d in m.documents.all()]} for m in reversed(messages)],
        'pending': [{'id': str(i.pk), 'status': i.status} for i in interactions], 'proposals': proposal_statuses,
        'pending_proposal':pending_reference(conversation),
        'context': conversation.context})


@never_cache
@login_required(redirect_field_name=None)
@require_safe
def download(request, document_id):
    document = get_object_or_404(Document, pk=document_id, conversation__user=request.user, conversation__deleted_at__isnull=True)
    response = FileResponse(document.file.open('rb'), as_attachment=True, filename=document.name, content_type='application/pdf')
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@never_cache
@login_required(redirect_field_name=None)
@require_POST
def delete_conversation(request, conversation_id):
    with transaction.atomic():
        # Same lock order as calendar confirmation: user, then conversation.
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        conversation = get_object_or_404(Conversation.objects.select_for_update(), pk=conversation_id, user=request.user)
        if request.POST.get('confirm') != 'yes':
            return json_error('Confirme a exclusão da conversa.')
        if conversation.deleted_at:
            return JsonResponse({'detail': 'Conversa excluída.'})
        if conversation.messages.filter(interaction__status__in=['queued', 'processing']).exists() or conversation.documents.filter(Q(status='processing') | Q(status='queued', phase='retry_queued')).exists():
            return json_error('Aguarde a resposta em processamento antes de excluir esta conversa.', 409)
        files = [(d.file.storage, d.file.name) for d in conversation.documents.all() if d.file.name]
        conversation.documents.all().delete()
        # Calendar events survive deleting their proposal's M2M association.
        conversation.proposals.all().delete()
        conversation.calendar_proposals.all().delete()
        # Keep only identifiers and metering metadata: deleting financial records
        # would refund spent credits or erase unknown reservations.
        conversation.messages.update(text='', payload={})
        conversation.title = 'Conversa excluída'
        conversation.context = {}
        conversation.deleted_at = timezone.now()
        conversation.save(update_fields=['title', 'context', 'deleted_at', 'updated_at'])
        AgentAudit.objects.create(actor=request.user, action='conversation.delete', target=f'Conversation:{conversation.pk}')
        for storage, name in files:
            transaction.on_commit(lambda storage=storage, name=name: storage.delete(name), robust=True)
    return JsonResponse({'detail': 'Conversa excluída.'})


@never_cache
@login_required(redirect_field_name=None)
@require_POST
@transaction.atomic
def proposal_action(request, proposal_id, action):
    get_user_model().objects.select_for_update().get(pk=request.user.pk)
    get_object_or_404(PlanProposal, pk=proposal_id, conversation__user=request.user, conversation__deleted_at__isnull=True)
    if request.POST.get('confirm') != 'yes':
        return json_error('É necessária confirmação explícita da ação.')
    try:
        if action == 'confirm':
            proposal, changed = confirm_proposal(request.user, proposal_id)
            text = f'{proposal.events.count()} sessões adicionadas ao calendário.' if changed else 'Este plano já foi adicionado ao calendário.'
        elif action == 'cancel':
            proposal = cancel_proposal(request.user, proposal_id)
            text = 'Proposta cancelada. Nenhum evento foi adicionado.'
        else:
            return json_error('Ação desconhecida.')
        return JsonResponse({'detail': text, 'status': proposal.status})
    except ValidationError as exc:
        return json_error(' '.join(exc.messages), 409)


@never_cache
@login_required(redirect_field_name=None)
@require_POST
def calendar_proposal_action(request, proposal_id, action):
    from .calendar_actions import resolve
    from .models import CalendarProposal
    get_object_or_404(CalendarProposal, pk=proposal_id, conversation__user=request.user, conversation__deleted_at__isnull=True)
    if request.POST.get('confirm') != 'yes':
        return json_error('Confirme explicitamente a ação.')
    try:
        version = int(request.POST.get('version', ''))
        result = resolve(request.user, proposal_id, version, action)
        return JsonResponse({'detail': result['text'], 'status': 'confirmed' if action == 'confirm' else 'cancelled'})
    except (ValueError, ValidationError) as exc:
        return json_error(' '.join(exc.messages) if isinstance(exc, ValidationError) else 'Confira a versão da proposta.', 409)


@never_cache
@login_required(redirect_field_name=None)
@require_POST
@transaction.atomic
def cancel_interaction(request, interaction_id):
    get_user_model().objects.select_for_update().get(pk=request.user.pk)
    interaction = get_object_or_404(Interaction.objects.select_for_update(), pk=interaction_id,
        message__conversation__user=request.user, message__conversation__deleted_at__isnull=True)
    if interaction.status not in ('queued', 'processing'):
        return JsonResponse({'detail': 'Esta solicitação já terminou.'})
    if interaction.reason == 'action_committed':
        return JsonResponse({'detail': 'As alterações já foram aplicadas. Aguarde a conclusão da resposta.'})
    interaction.status, interaction.reason, interaction.finished_at = 'cancelled', 'user_cancelled', timezone.now()
    interaction.save(update_fields=['status', 'reason', 'finished_at'])
    text = 'Solicitação interrompida. Suas informações foram preservadas.'
    Message.objects.create(conversation=interaction.message.conversation, role='assistant', text=text, payload={'kind':'message','text':text})
    return JsonResponse({'detail': text})
