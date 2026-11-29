from django import forms

from .documents import validate_uploads
from .models import AgentPolicy, CreditPurchase, ModelPrice, PlanningRule, ScientificArticle, ScientificEvidence, UserQuota


class QuotaForm(forms.ModelForm):
    class Meta:
        model = UserQuota
        fields = ['daily_tokens', 'monthly_tokens', 'disabled']
        labels = {'daily_tokens': 'Tokens por dia', 'monthly_tokens': 'Tokens por mês', 'disabled': 'Suspender acesso ao assistente'}


class PolicyForm(forms.ModelForm):
    class Meta:
        model = AgentPolicy
        fields = ['external_calls_allowed', 'selected_model', 'allowed_models', 'input_tokens', 'output_tokens', 'interaction_tokens', 'calls_per_interaction', 'context_chars', 'daily_tokens', 'monthly_tokens', 'global_monthly_tokens', 'calls_per_minute', 'messages_per_minute', 'files_per_message', 'file_mb', 'max_pages', 'storage_mb_per_user', 'financial_safety_margin_usd']
        fields += ['interpretation_output_tokens']

    def clean(self):
        from django.conf import settings
        data = super().clean()
        model = data.get('selected_model') or settings.AGENT_MODEL
        if data.get('external_calls_allowed') and not ModelPrice.objects.filter(model=model).exists():
            raise forms.ValidationError('Cadastre os preços do modelo antes de permitir chamadas externas.')
        return data


class PurchaseForm(forms.ModelForm):
    class Meta:
        model = CreditPurchase
        fields = ['amount_usd', 'reference']


class PriceForm(forms.ModelForm):
    class Meta:
        model = ModelPrice
        fields = ['model', 'version', 'input_per_million', 'cached_per_million', 'output_per_million', 'cache_write_per_million', 'cache_write_12h_per_million']


class ArticleForm(forms.ModelForm):
    class Meta:
        model = ScientificArticle
        fields = ['title', 'citation', 'authors', 'year', 'doi', 'source_url', 'category', 'tags', 'file']

    def clean_file(self):
        file = self.cleaned_data['file']
        if hasattr(file, 'content_type'):
            validate_uploads([file], AgentPolicy.current())
        return file


class EvidenceForm(forms.ModelForm):
    source_version = forms.IntegerField(widget=forms.HiddenInput)

    class Meta:
        model = ScientificEvidence
        fields = ['interpretation', 'review_status', 'source_version']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk: self.fields['source_version'].initial = self.instance.article.version

    def clean(self):
        data = super().clean()
        if self.instance.pk and data.get('source_version') != self.instance.article.version:
            raise forms.ValidationError('A fonte mudou desde a revisão. Reabra o artigo e confira a nova versão.')
        return data


class RuleForm(forms.ModelForm):
    class Meta:
        model = PlanningRule
        fields = ['name', 'evidence', 'parameters', 'justification', 'active']

    def clean(self):
        data = super().clean()
        evidence = data.get('evidence')
        if data.get('active') and (not evidence or not evidence.approved):
            raise forms.ValidationError('Selecione uma evidência real aprovada antes de ativar a regra.')
        return data
