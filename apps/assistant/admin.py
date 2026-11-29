from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (AgentPolicy, ModelPrice, UserQuota, Interaction, LLMCall,
                     ScientificArticle, ScientificEvidence, PlanningRule, AgentAudit, CreditPurchase, BudgetAlert, ArticleRevision, ComponentRun, RuleRevision)


class AuditedAdmin(admin.ModelAdmin):
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        AgentAudit.objects.create(actor=request.user, action='admin.update' if change else 'admin.create', target=f'{obj._meta.label}:{obj.pk}')

    def delete_model(self, request, obj):
        AgentAudit.objects.create(actor=request.user, action='admin.delete', target=f'{obj._meta.label}:{obj.pk}')
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            self.delete_model(request, obj)


@admin.register(AgentPolicy)
class PolicyAdmin(AuditedAdmin):
    readonly_fields = ('provider_block_reason',)
    actions = ('reenable_provider',)

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_change_permission(request, obj)

    @admin.action(description='Reabilitar provedor após corrigir chave/créditos no fornecedor', permissions=['change'])
    def reenable_provider(self, request, queryset):
        from django.db import transaction
        with transaction.atomic():
            policy = AgentPolicy.objects.select_for_update().get(pk=1)
            policy.provider_block_reason = ''
            policy.save(update_fields=['provider_block_reason','updated_at'])
            AgentAudit.objects.create(actor=request.user, action='provider.reenable', target='AgentPolicy:1')
        self.message_user(request, 'Bloqueio do fornecedor removido. A trava de ativação do ambiente e o saldo cumulativo continuam obrigatórios.')
    def has_add_permission(self, request):
        return request.user.is_superuser and not AgentPolicy.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ModelPrice)
class PriceAdmin(AuditedAdmin):
    list_display = ('model', 'version', 'input_per_million', 'cached_per_million', 'cache_write_per_million', 'output_per_million', 'created_at')

    def has_add_permission(self, request):
        return request.user.is_superuser and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UserQuota)
class QuotaAdmin(AuditedAdmin):
    list_display = ('user_id', 'daily_tokens', 'monthly_tokens', 'disabled')
    raw_id_fields = ('user',)


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class CallInline(admin.TabularInline):
    model = LLMCall
    extra = 0
    can_delete = False
    fields = ('component', 'provider', 'model', 'status', 'error_code', 'input_tokens', 'output_tokens', 'cached_tokens', 'cache_write_tokens', 'cache_write_12h_tokens', 'reasoning_tokens', 'cost_usd', 'reserved_tokens', 'reserved_usd', 'price', 'duration_ms')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Interaction)
class InteractionAdmin(ReadOnlyAdmin):
    list_display = ('id', 'created_at', 'intent', 'scope', 'status', 'duration_ms', 'reason')
    list_filter = ('status', 'intent', 'scope', 'created_at')
    search_fields = ('id', 'message__conversation__id', 'message__conversation__user__id')
    fields = ('id', 'created_at', 'started_at', 'finished_at', 'intent', 'scope', 'status', 'reason', 'duration_ms', 'components')
    readonly_fields = fields
    inlines = (CallInline,)


@admin.register(LLMCall)
class CallAdmin(ReadOnlyAdmin):
    list_display = ('interaction_id', 'component', 'provider', 'model', 'status', 'input_tokens', 'output_tokens', 'cost_usd', 'created_at')
    list_filter = ('model', 'provider', 'component', 'status', 'created_at')
    fields = ('interaction_id', 'component', 'provider', 'model', 'status', 'error_code', 'input_tokens', 'output_tokens', 'cached_tokens', 'cache_write_tokens', 'cache_write_12h_tokens', 'reasoning_tokens', 'cost_usd', 'reserved_tokens', 'reserved_usd', 'price', 'duration_ms', 'created_at')
    readonly_fields = fields


@admin.register(ScientificArticle)
class ArticleAdmin(AuditedAdmin):
    list_display = ('title','authors','year','category','version','status','created_at')
    list_filter=('category','status','year')
    search_fields=('title','authors','citation','doi')
    readonly_fields = ('version','content_hash','status','processing_started_at', 'extracted', 'warning', 'created_at')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

    def get_form(self, request, obj=None, **kwargs):
        base = super().get_form(request, obj, **kwargs)
        from .documents import validate_uploads
        class ArticleForm(base):
            def clean_file(self):
                file = self.cleaned_data['file']
                if hasattr(file, 'content_type'):
                    validate_uploads([file], AgentPolicy.current())
                return file
        return ArticleForm


@admin.register(ScientificEvidence)
class EvidenceAdmin(AuditedAdmin):
    list_display = ('article', 'page', 'review_status','approved', 'reviewed_by', 'reviewed_at')
    list_filter = ('approved','review_status','article__category')
    readonly_fields = ('approved','reviewed_by', 'reviewed_at','embedding','embedding_version','extraction_method')
    actions=('approve_evidence','reject_evidence')

    @admin.action(description='Aprovar trechos selecionados após revisão humana',permissions=['change'])
    def approve_evidence(self,request,queryset):
        for evidence in queryset:
            evidence.approved=True; evidence.reviewed_by=request.user; evidence.reviewed_at=timezone.now()
            try:
                evidence.save()
                AgentAudit.objects.create(actor=request.user,action='science.approve',target=str(evidence.pk))
            except ValidationError:
                self.message_user(request,f'Evidência {evidence.pk}: o trecho precisa corresponder à página.',level=messages.ERROR)

    @admin.action(description='Rejeitar trechos selecionados',permissions=['change'])
    def reject_evidence(self,request,queryset):
        for evidence in queryset:
            evidence.approved=False; evidence.review_status='rejected'; evidence.reviewed_by=request.user; evidence.reviewed_at=timezone.now(); evidence.save()
            AgentAudit.objects.create(actor=request.user,action='science.reject',target=str(evidence.pk))

    def save_model(self, request, obj, form, change):
        obj.approved=obj.review_status=='approved'
        if obj.review_status in ('approved','rejected'):
            obj.reviewed_by, obj.reviewed_at = request.user, timezone.now()
        else:
            obj.reviewed_by, obj.reviewed_at = None, None
        super().save_model(request, obj, form, change)


@admin.register(PlanningRule)
class RuleAdmin(AuditedAdmin):
    list_display = ('name', 'version', 'active', 'evidence')
    list_filter = ('active',)


@admin.register(AgentAudit)
class AuditAdmin(ReadOnlyAdmin):
    list_display = ('created_at', 'actor_id', 'action', 'target')
    list_filter = ('action', 'created_at')


@admin.register(CreditPurchase)
class CreditAdmin(admin.ModelAdmin):
    list_display = ('created_at','amount_usd','reference','recorded_by_id')
    fields = ('amount_usd','reference','recorded_by','created_at')
    readonly_fields = ('recorded_by','created_at')

    def has_add_permission(self, request):
        return request.user.is_superuser and super().has_add_permission(request)

    def save_model(self, request, obj, form, change):
        obj.recorded_by = request.user
        super().save_model(request,obj,form,change)

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BudgetAlert)
class BudgetAlertAdmin(ReadOnlyAdmin):
    list_display = ('created_at','threshold','credits_usd','committed_usd')
    list_filter = ('threshold',)


@admin.register(ArticleRevision)
class ArticleRevisionAdmin(ReadOnlyAdmin):
    list_display=('article','version','created_at')


@admin.register(ComponentRun)
class ComponentRunAdmin(ReadOnlyAdmin):
    list_display=('interaction_id','component','status','duration_ms','created_at')
    list_filter=('component','status')


@admin.register(RuleRevision)
class RuleRevisionAdmin(ReadOnlyAdmin):
    list_display=('rule_id','version','created_at')
