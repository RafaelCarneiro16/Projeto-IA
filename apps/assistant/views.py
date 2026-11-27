import json
from datetime import timedelta
import uuid

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST, require_safe

from .actions import cancel_proposal, confirm_proposal
from .documents import attach_files, validate_uploads
from .models import AgentPolicy, Conversation, Document, Interaction, Message, PlanProposal, UserQuota
from .orchestrator import run_interaction
from .planning import validate_facts


@never_cache
@require_safe
def index(request):
    return render(request, "assistant/index.html", {'provider': settings.AGENT_PROVIDER, 'external_enabled': settings.AGENT_EXTERNAL_CALLS_ENABLED})


def json_error(text, status=400):
    return JsonResponse({'detail': text}, status=status)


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
        action = raw.get('action', '')
        if action not in ('', 'planning', 'general', 'replan'):
            raise ValidationError('Ação desconhecida.')
        key = uuid.UUID(raw.get('request_key', ''))
        conversation_id = uuid.UUID(raw['conversation_id']) if raw.get('conversation_id') else None
        policy = AgentPolicy.current()
        validate_uploads(uploads, policy)
        with transaction.atomic():
            policy = AgentPolicy.objects.select_for_update().get(pk=1)
            if conversation_id:
                conversation = get_object_or_404(Conversation, pk=conversation_id, user=request.user)
            else:
                existing = Message.objects.filter(conversation__user=request.user, request_key=key).first()
                conversation = existing.conversation if existing else None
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
            message = Message.objects.create(conversation=conversation, role='user', text=text.strip() or 'Analisar os documentos enviados', payload={'action': action, 'facts': facts}, request_key=key)
            attach_files(message, uploads)
            interaction = Interaction.objects.create(message=message)
            conversation.save(update_fields=['updated_at'])
        if not uploads:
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
    return JsonResponse({'conversations': [{'id': str(c.pk), 'title': c.title} for c in Conversation.objects.filter(user=request.user)[:50]],
        'limits': {'files': policy.files_per_message, 'file_mb': policy.file_mb}, 'provider': settings.AGENT_PROVIDER})


@never_cache
@login_required(redirect_field_name=None)
@require_safe
def history(request, conversation_id):
    conversation = get_object_or_404(Conversation, pk=conversation_id, user=request.user)
    messages = list(conversation.messages.order_by('-created_at').prefetch_related('documents')[:200])
    interactions = Interaction.objects.filter(message__conversation=conversation, status__in=['queued', 'processing'])
    proposal_statuses = {str(p.pk): p.status for p in conversation.proposals.all()}
    return JsonResponse({'messages': [{'id': str(m.pk), 'role': m.role, 'text': m.text, 'payload': m.payload,
        'documents': [{'id': str(d.pk), 'name': d.name, 'status': d.status,'pages':d.pages,'progress':d.progress,'phase':d.phase,'warning':d.warning} for d in m.documents.all()]} for m in reversed(messages)],
        'pending': [{'id': str(i.pk), 'status': i.status} for i in interactions], 'proposals': proposal_statuses,
        'context': conversation.context})


@never_cache
@login_required(redirect_field_name=None)
@require_safe
def download(request, document_id):
    document = get_object_or_404(Document, pk=document_id, conversation__user=request.user)
    response = FileResponse(document.file.open('rb'), as_attachment=True, filename=document.name, content_type='application/pdf')
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@never_cache
@login_required(redirect_field_name=None)
@require_POST
def proposal_action(request, proposal_id, action):
    get_object_or_404(PlanProposal, pk=proposal_id, conversation__user=request.user)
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
