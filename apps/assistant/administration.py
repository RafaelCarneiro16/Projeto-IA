"""Dedicated administration; account/document content never enters monitoring views."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .access import administrative, require_superuser, set_access
from .administration_forms import ArticleForm, EvidenceForm, PolicyForm, PriceForm, PurchaseForm, QuotaForm, RuleForm
from .dashboard import monitoring_context
from .models import AgentAudit, AgentPolicy, ComponentRun, CreditPurchase, Document, Interaction, LLMCall, ModelPrice, PlanningRule, RuleRevision, ScientificArticle, ScientificEvidence, UserQuota
from .scientific_base import SCIENTIFIC_BASE

MODULES = [('overview', 'Visão geral'), ('users', 'Usuários e permissões'), ('tokens', 'Consumo de tokens'),
           ('interactions', 'Histórico de interações'), ('finance', 'Controle financeiro'),
           ('science', 'Base científica'), ('settings', 'Configurações do agente'),
           ('documents', 'Processamento documental'), ('audit', 'Auditoria')]


def page(request, module, **context):
    return render(request, 'administration/index.html', {'module': module, 'modules': MODULES,
        'module_title': dict(MODULES)[module], 'query': request.GET.urlencode(), **context})


def paginated(request, rows):
    return Paginator(rows, 30).get_page(request.GET.get('page'))


def check_permission(request, permission):
    if not request.user.has_perm(permission):
        raise PermissionDenied


@never_cache
@administrative
@require_safe
def overview(request, module='overview'):
    if module not in dict(MODULES):
        raise PermissionDenied
    context = {}
    if module in ('overview', 'tokens', 'interactions', 'finance'):
        context = monitoring_context(request)
        context['rows'] = paginated(request, context['interaction_queryset'])
        # Use the same metering snapshot for daily, weekly and monthly charts.
        grouped = defaultdict(lambda: {'tokens': 0, 'cost': Decimal(0), 'interactions': 0})
        granularity = request.GET.get('granularity', 'day')
        for row in context['chart']:
            day = date.fromisoformat(row['day'])
            if granularity == 'week': day -= timedelta(days=day.weekday())
            elif granularity == 'month': day = day.replace(day=1)
            for key in ('tokens', 'cost', 'interactions'): grouped[str(day)][key] += row[key]
        peak = max([r['tokens'] for r in grouped.values()] or [1]) or 1
        cost_peak = max([r['cost'] for r in grouped.values()] or [1]) or 1
        context['chart'] = [{'day': key, **value, 'width': round(value['tokens'] / peak * 100), 'cost_width': round(value['cost'] / cost_peak * 100)} for key, value in sorted(grouped.items())]
        context['purchases'] = CreditPurchase.objects.order_by('-created_at')[:30]
        context['prices'] = ModelPrice.objects.order_by('-created_at')[:30]
    elif module == 'users':
        check_permission(request, 'assistant.manage_eleva_users')
        users = get_user_model().objects.all().order_by('username')
        if request.GET.get('q'):
            users = users.filter(Q(username__icontains=request.GET['q']) | Q(email__icontains=request.GET['q']) | Q(first_name__icontains=request.GET['q']))
        context['rows'] = paginated(request, users)
    elif module == 'science':
        evidence_rows = ScientificEvidence.objects.select_related('article').order_by('pk')
        status = request.GET.get('review', 'pending')
        evidence_rows = evidence_rows.filter(review_status=status)
        context.update(articles=ScientificArticle.objects.annotate(evidence_count=Count('evidence')).order_by('-created_at'),
            evidence=Paginator(evidence_rows, 20).get_page(request.GET.get('evidence_page')), review_status=status,
            rules=PlanningRule.objects.select_related('evidence').order_by('pk'), revisions=RuleRevision.objects.order_by('-created_at')[:30],
            curated_rules=SCIENTIFIC_BASE['rules'])
    elif module == 'documents':
        context['rows'] = paginated(request, Document.objects.select_related('conversation', 'interpretation').order_by('-created_at'))
        context['document_states'] = Document.objects.values('status').annotate(total=Count('pk')).order_by('status')
    elif module == 'audit':
        rows = AgentAudit.objects.order_by('-created_at')
        if request.GET.get('q'): rows = rows.filter(Q(action__icontains=request.GET['q']) | Q(target__icontains=request.GET['q']))
        context['rows'] = paginated(request, rows)
    elif module == 'settings':
        context.update(policy=AgentPolicy.current(), environment_enabled=settings.AGENT_EXTERNAL_CALLS_ENABLED)
    return page(request, module, **context)


def _filtered_interactions(request):
    # Reuse the monitoring filters without exposing private message text.
    context = monitoring_context(request)
    return Interaction.objects.filter(pk__in=[row.pk for row in context['interactions']]).select_related('message__conversation').order_by('-created_at')


@never_cache
@administrative
@require_http_methods(['GET', 'POST'])
def user_detail(request, user_id):
    check_permission(request, 'assistant.manage_eleva_users')
    target = get_object_or_404(get_user_model(), pk=user_id)
    quota = UserQuota.objects.filter(user=target).first() or UserQuota(user=target, daily_tokens=AgentPolicy.current().daily_tokens, monthly_tokens=AgentPolicy.current().monthly_tokens)
    form = QuotaForm(request.POST if request.method == 'POST' and request.POST.get('action') == 'quota' else None, instance=quota)
    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            if action in ('role', 'activation'):
                if action == 'activation' and request.POST.get('active') not in ('yes', 'no'):
                    raise ValidationError('Estado de ativação inválido.')
                set_access(request.user, target, role=request.POST.get('role') if action == 'role' else None,
                    active=(request.POST.get('active') == 'yes') if action == 'activation' else None)
            elif action == 'quota':
                if not request.user.is_superuser and (target.is_staff or target.is_superuser): raise PermissionDenied
                if not form.is_valid():
                    raise ValidationError('Confira os limites informados.')
                with transaction.atomic():
                    form.save()
                    AgentAudit.objects.create(actor=request.user, action='users.quota.update', target=f'User:{target.pk}')
            else: raise ValidationError('Ação inválida.')
            messages.success(request, 'Conta atualizada.')
            return redirect('administration:user', user_id=target.pk)
        except ValidationError as error:
            messages.error(request, ' '.join(error.messages))
    # Never query or render conversations/documents as account content.
    from django.http import QueryDict
    original = request.GET
    request.GET = QueryDict(f'user={target.pk}')
    usage = monitoring_context(request)
    request.GET = original
    return page(request, 'users', account=target, form=form, permissions=sorted(target.get_all_permissions()), account_groups=target.groups.all(), **usage)


@never_cache
@administrative
@require_safe
def interaction_detail(request, interaction_id):
    row = get_object_or_404(Interaction.objects.select_related('message__conversation'), pk=interaction_id)
    return page(request, 'interactions', interaction=row, calls=row.calls.select_related('price').all(), steps=row.steps.all(), document_count=row.message.documents.count())


@never_cache
@administrative
@require_http_methods(['GET', 'POST'])
def configuration(request, kind):
    require_superuser(request.user)
    types = {'policy': (PolicyForm, AgentPolicy.current()), 'purchase': (PurchaseForm, None), 'price': (PriceForm, None)}
    if kind not in types: raise PermissionDenied
    form_class, instance = types[kind]
    form = form_class(request.POST if request.method == 'POST' else None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            AgentPolicy.objects.select_for_update().get(pk=1)
            require_superuser(get_user_model().objects.get(pk=request.user.pk))
            obj = form.save(commit=False)
            if kind == 'purchase': obj.recorded_by = request.user
            obj.save()
            AgentAudit.objects.create(actor=request.user, action=f'configuration.{kind}.update', target=f'{obj._meta.label}:{obj.pk}')
        messages.success(request, 'Configuração registrada. Nenhuma compra externa foi executada.')
        return redirect('administration:module', module='settings' if kind == 'policy' else 'finance')
    return page(request, 'settings' if kind == 'policy' else 'finance', form=form, form_title={'policy': 'Configurações e limites globais', 'purchase': 'Registrar créditos já adquiridos', 'price': 'Nova versão de preços'}[kind])


@never_cache
@administrative
@require_http_methods(['GET', 'POST'])
def science_edit(request, kind, object_id=None):
    types = {'article': (ScientificArticle, ArticleForm), 'evidence': (ScientificEvidence, EvidenceForm), 'rule': (PlanningRule, RuleForm)}
    if kind not in types: raise PermissionDenied
    model, form_class = types[kind]
    check_permission(request, f'assistant.{"change" if object_id else "add"}_{model._meta.model_name}')
    obj = get_object_or_404(model, pk=object_id) if object_id else None
    if kind == 'evidence' and obj is None: raise PermissionDenied
    form = form_class(request.POST if request.method == 'POST' else None, request.FILES or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                value = form.save(commit=False)
                if kind == 'evidence':
                    article = ScientificArticle.objects.select_for_update().get(pk=value.article_id)
                    fresh = ScientificEvidence.objects.select_for_update().get(pk=value.pk)
                    if article.version != form.cleaned_data['source_version'] or fresh.text != value.text or fresh.page != value.page:
                        raise ValidationError('O trecho ou a fonte mudou. Confira a versão atual antes de aprovar.')
                    value.article = article
                    value.approved = value.review_status == 'approved'
                    value.reviewed_by = request.user; value.reviewed_at = timezone.now()
                    value.full_clean()
                value.save()
                AgentAudit.objects.create(actor=request.user, action=f'science.{kind}.{getattr(value, "review_status", "save")}', target=str(value.pk))
            messages.success(request, 'Registro científico salvo. A revisão humana determina a aprovação.')
            return redirect('administration:module', module='science')
        except ValidationError as error: form.add_error(None, error)
    return page(request, 'science', form=form, form_title={'article': 'Artigo científico', 'evidence': 'Revisão de evidência', 'rule': 'Regra pedagógica'}[kind], evidence_review=obj if kind == 'evidence' else None)


@never_cache
@administrative
@require_safe
def article_file(request, object_id):
    check_permission(request, 'assistant.view_scientificarticle')
    article = get_object_or_404(ScientificArticle, pk=object_id)
    return FileResponse(article.file.open('rb'), as_attachment=True, filename='artigo-cientifico.pdf', content_type='application/pdf')


@never_cache
@administrative
@require_POST
@transaction.atomic
def reenable_provider(request):
    require_superuser(request.user)
    policy = AgentPolicy.objects.select_for_update().get(pk=1)
    require_superuser(get_user_model().objects.get(pk=request.user.pk))
    if request.POST.get('confirm') != 'yes':
        messages.error(request, 'Confirme que a causa do bloqueio foi corrigida.')
        return redirect('administration:module', module='settings')
    policy.provider_block_reason = ''
    policy.save(update_fields=['provider_block_reason', 'updated_at'])
    AgentAudit.objects.create(actor=request.user, action='provider.reenable', target='AgentPolicy:1')
    messages.success(request, 'Bloqueio removido. Travas, cotas e saldo continuam obrigatórios.')
    return redirect('administration:module', module='settings')


@never_cache
@administrative
@require_POST
@transaction.atomic
def retry_document(request, document_id):
    check_permission(request, 'assistant.change_document')
    document = get_object_or_404(Document.objects.select_for_update(), pk=document_id)
    if document.status != 'failed':
        messages.error(request, 'Somente documentos com falha podem ser reenfileirados.')
    else:
        document.status = 'queued'; document.phase = 'retry_queued'; document.progress = 0
        document.save(update_fields=['status', 'phase', 'progress', 'updated_at'])
        AgentAudit.objects.create(actor=request.user, action='document.retry', target=f'Document:{document.pk}')
        messages.success(request, 'Extração local reenfileirada. Nenhuma consulta paga foi solicitada.')
    return redirect('administration:module', module='documents')
