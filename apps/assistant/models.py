import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


def private_pdf_path(instance, filename):
    return f"assistant/private/{instance.conversation.user_id}/{uuid.uuid4()}.pdf"


def scientific_pdf_path(instance, filename):
    return f"assistant/science/{uuid.uuid4()}.pdf"


class AgentPolicy(models.Model):
    """Singleton also serves as the global reservation/admission mutex."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    input_tokens = models.PositiveIntegerField(default=6000, validators=[MinValueValidator(100), MaxValueValidator(32000)])
    output_tokens = models.PositiveIntegerField(default=1000, validators=[MinValueValidator(100), MaxValueValidator(8000)])
    interpretation_output_tokens = models.PositiveIntegerField(default=4000, validators=[MinValueValidator(100), MaxValueValidator(8000)], help_text='Saída estruturada de conceitos e questões. Mantém cotas e orçamento financeiro globais.')
    interaction_tokens = models.PositiveIntegerField(default=14000, validators=[MinValueValidator(200), MaxValueValidator(80000)])
    daily_tokens = models.PositiveIntegerField(default=30000)
    monthly_tokens = models.PositiveIntegerField(default=200000)
    global_monthly_tokens = models.PositiveIntegerField(default=2000000)
    financial_safety_margin_usd = models.DecimalField(max_digits=12, decimal_places=6, default=Decimal('.25'), validators=[MinValueValidator(Decimal('.25'))], help_text='Reserva fixa cumulativa. Não renova por mês. Mínimo US$ 0,25.')
    provider_block_reason = models.CharField(max_length=40, blank=True, editable=False)
    calls_per_interaction = models.PositiveSmallIntegerField(default=2, validators=[MinValueValidator(1), MaxValueValidator(4)])
    messages_per_minute = models.PositiveSmallIntegerField(default=6, validators=[MinValueValidator(1), MaxValueValidator(60)])
    calls_per_minute = models.PositiveSmallIntegerField(default=6)
    files_per_message = models.PositiveSmallIntegerField(default=10, validators=[MinValueValidator(1), MaxValueValidator(10)])
    file_mb = models.PositiveSmallIntegerField(default=15, validators=[MinValueValidator(1), MaxValueValidator(50)])
    max_pages = models.PositiveSmallIntegerField(default=200, validators=[MinValueValidator(1), MaxValueValidator(1000)])
    storage_mb_per_user = models.PositiveIntegerField(default=500, validators=[MinValueValidator(1), MaxValueValidator(10000)])
    context_chars = models.PositiveIntegerField(default=12000, validators=[MinValueValidator(1000), MaxValueValidator(80000)])
    allowed_models = models.JSONField(default=list, blank=True)
    selected_model = models.CharField(max_length=100,blank=True,help_text='Vazio usa AGENT_MODEL. Deve estar na lista permitida e ter preços cadastrados.')
    external_calls_allowed = models.BooleanField(default=True, help_text='Autorização administrativa; a trava do ambiente também precisa estar habilitada.')
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if self.pk != 1:
            raise ValidationError('Existe somente uma política global (id 1).')
        if not isinstance(self.allowed_models, list) or any(not isinstance(m, str) for m in self.allowed_models):
            raise ValidationError('Modelos permitidos deve ser uma lista de identificadores.')
        if self.selected_model and self.selected_model not in (self.allowed_models or ['gpt-6-luna']):
            raise ValidationError('O modelo selecionado precisa estar na lista permitida.')

    @classmethod
    def current(cls):
        return cls.objects.get_or_create(pk=1)[0]

    def __str__(self):
        return 'Limites globais do agente'


class ModelPrice(models.Model):
    model = models.CharField(max_length=100)
    version = models.CharField(max_length=80)
    input_per_million = models.DecimalField(max_digits=12, decimal_places=6, validators=[MinValueValidator(0)])
    cached_per_million = models.DecimalField(max_digits=12, decimal_places=6, validators=[MinValueValidator(0)])
    output_per_million = models.DecimalField(max_digits=12, decimal_places=6, validators=[MinValueValidator(0)])
    cache_write_per_million = models.DecimalField(max_digits=12, decimal_places=6, null=True, blank=True, validators=[MinValueValidator(0)])
    cache_write_12h_per_million = models.DecimalField(max_digits=12, decimal_places=6, null=True, blank=True, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['model', 'version'], name='agent_model_price_version')]

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError('Preços históricos são imutáveis. Crie uma nova versão.')
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.model} / {self.version}'


class UserQuota(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    daily_tokens = models.PositiveIntegerField(default=30000)
    monthly_tokens = models.PositiveIntegerField(default=200000)
    disabled = models.BooleanField(default=False)


class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=120, default='Nova conversa')
    context = models.JSONField(default=dict, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']


class CalendarProposal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='calendar_proposals')
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=15, default='pending')
    operations = models.JSONField(default=list)
    targets = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['conversation', 'version'], name='agent_calendar_version')]


class Document(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='documents')
    name = models.CharField(max_length=180)
    file = models.FileField(upload_to=private_pdf_path)
    sha256 = models.CharField(max_length=64)
    size_bytes = models.PositiveBigIntegerField(default=0)
    status = models.CharField(max_length=20, default='queued')
    pages = models.PositiveIntegerField(default=0)
    analysis = models.JSONField(default=dict, blank=True)
    warning = models.CharField(max_length=500, blank=True)
    progress = models.PositiveSmallIntegerField(default=0)
    phase = models.CharField(max_length=40,default='queued')
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['conversation', 'sha256'], name='agent_document_dedupe')]


class DocumentChunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='chunks')
    page = models.PositiveIntegerField()
    text = models.TextField()
    fingerprint = models.CharField(max_length=64)
    embedding = models.JSONField(default=list,blank=True)
    embedding_version = models.CharField(max_length=80,blank=True)


class MaterialInterpretation(models.Model):
    document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name='interpretation')
    fingerprint = models.CharField(max_length=64)
    engine_version = models.CharField(max_length=50)
    model = models.CharField(max_length=100)
    data = models.JSONField(default=dict)
    coverage = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        permissions = [('manage_eleva_users', 'Gerenciar contas e cotas na ELEVA')]


class Message(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=12, choices=[('user', 'Usuário'), ('assistant', 'Assistente')])
    text = models.TextField(max_length=8000)
    payload = models.JSONField(default=dict, blank=True)
    documents = models.ManyToManyField(Document, blank=True)
    request_key = models.UUIDField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']
        constraints = [models.UniqueConstraint(fields=['conversation', 'request_key'], name='agent_message_idempotency')]


class Interaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.OneToOneField(Message, on_delete=models.CASCADE, related_name='interaction')
    status = models.CharField(max_length=20, default='queued')
    heartbeat_at = models.DateTimeField(null=True, blank=True)
    intent = models.CharField(max_length=30, blank=True)
    scope = models.CharField(max_length=20, blank=True)
    reason = models.CharField(max_length=200, blank=True)
    components = models.JSONField(default=list, blank=True)
    duration_ms = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)


class ComponentRun(models.Model):
    interaction=models.ForeignKey(Interaction,on_delete=models.CASCADE,related_name='steps')
    component=models.CharField(max_length=40)
    status=models.CharField(max_length=20)
    duration_ms=models.PositiveIntegerField()
    created_at=models.DateTimeField(auto_now_add=True)


class LLMCall(models.Model):
    interaction = models.ForeignKey(Interaction, on_delete=models.PROTECT, related_name='calls')
    component = models.CharField(max_length=30)
    provider = models.CharField(max_length=20)
    model = models.CharField(max_length=100)
    status = models.CharField(max_length=20, default='reserved')
    reserved_tokens = models.PositiveIntegerField()
    reserved_usd = models.DecimalField(max_digits=12, decimal_places=8, default=0)
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    cached_tokens = models.PositiveIntegerField(null=True, blank=True)
    cache_write_tokens = models.PositiveIntegerField(null=True, blank=True)
    cache_write_12h_tokens = models.PositiveIntegerField(null=True, blank=True)
    reasoning_tokens = models.PositiveIntegerField(null=True, blank=True)
    cost_usd = models.DecimalField(max_digits=12, decimal_places=8, null=True, blank=True)
    price = models.ForeignKey(ModelPrice, null=True, blank=True, on_delete=models.PROTECT)
    duration_ms = models.PositiveIntegerField(default=0)
    error_code = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class LearningDemand(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    conversation = models.ForeignKey(Conversation, null=True, blank=True, on_delete=models.SET_NULL)
    source_event = models.OneToOneField('calendar_app.Event',null=True,blank=True,on_delete=models.SET_NULL,related_name='learning_demand')
    key = models.CharField(max_length=64)
    objective = models.CharField(max_length=500)
    registered_at = models.DateTimeField()
    known_on = models.DateField(null=True, blank=True)
    initial_deadline = models.DateField()
    deadline = models.DateField()
    initial_urgency = models.CharField(max_length=30, blank=True)
    estimated_minutes = models.PositiveIntegerField(null=True, blank=True)
    available_minutes = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=15, default='proposed', choices=[('proposed','Proposta'),('active','Em andamento'),('completed','Concluída'),('cancelled','Cancelada')])
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user','key'],name='agent_unique_learning_demand')]


class PlanProposal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='proposals')
    demand = models.ForeignKey(LearningDemand, null=True, blank=True, on_delete=models.SET_NULL, related_name='proposals')
    status = models.CharField(max_length=15, default='pending')
    objective = models.CharField(max_length=500)
    data = models.JSONField(default=dict)
    events = models.ManyToManyField('calendar_app.Event', blank=True)
    replaces = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)


class ScientificArticle(models.Model):
    title = models.CharField(max_length=300)
    citation = models.TextField(help_text='Referência real, autores, ano e DOI/URL quando disponível.')
    authors = models.CharField(max_length=500,blank=True)
    year = models.PositiveSmallIntegerField(null=True,blank=True)
    doi = models.CharField(max_length=200,blank=True)
    source_url = models.URLField(blank=True)
    category = models.CharField(max_length=120,blank=True)
    tags = models.JSONField(default=list,blank=True)
    version = models.PositiveIntegerField(default=1)
    previous_version = models.ForeignKey('self',null=True,blank=True,on_delete=models.PROTECT)
    file = models.FileField(upload_to=scientific_pdf_path)
    content_hash=models.CharField(max_length=64,blank=True,db_index=True)
    status = models.CharField(max_length=20, default='queued')
    processing_started_at=models.DateTimeField(null=True,blank=True)
    extracted = models.JSONField(default=dict, blank=True)
    warning = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    def clean(self):
        if not isinstance(self.tags,list) or len(self.tags)>30 or any(not isinstance(t,str) or len(t)>80 for t in self.tags):
            raise ValidationError('Use até 30 tags textuais de até 80 caracteres.')

    def save(self,*args,**kwargs):
        from django.db import transaction
        import hashlib
        if self.file and not self.file._committed:
            self.content_hash=hashlib.file_digest(self.file.file,'sha256').hexdigest()
            self.file.seek(0)
        elif self.file and self.file.storage.exists(self.file.name):
            with self.file.open('rb') as stream:
                self.content_hash=hashlib.file_digest(stream,'sha256').hexdigest()
        with transaction.atomic():
            if self.pk:
                old=type(self).objects.select_for_update().filter(pk=self.pk).first()
                fields=('title','citation','authors','year','doi','source_url','category','tags')
                if old and (str(old.file)!=str(self.file) or any(getattr(old,k)!=getattr(self,k) for k in fields)):
                    ArticleRevision.objects.create(article=self,version=old.version,file_name=str(old.file),metadata={k:getattr(old,k) for k in fields},extracted=old.extracted,
                        evidence=list(old.evidence.values('page','text','interpretation','approved','review_status')))
                    self.version=old.version+1
                    self.evidence.update(approved=False,review_status='pending',reviewed_by=None,reviewed_at=None)
                    if str(old.file)!=str(self.file):
                        self.status='queued'; self.extracted={}; self.warning=''
            return super().save(*args,**kwargs)


class ArticleRevision(models.Model):
    article=models.ForeignKey(ScientificArticle,on_delete=models.PROTECT,related_name='revisions')
    version=models.PositiveIntegerField()
    file_name=models.CharField(max_length=500)
    metadata=models.JSONField(default=dict)
    extracted=models.JSONField(default=dict)
    evidence=models.JSONField(default=list)
    created_at=models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints=[models.UniqueConstraint(fields=['article','version'],name='agent_article_revision_unique')]


class ScientificEvidence(models.Model):
    article = models.ForeignKey(ScientificArticle, on_delete=models.CASCADE, related_name='evidence')
    page = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    text = models.TextField()
    interpretation = models.TextField(blank=True)
    embedding = models.JSONField(default=list,blank=True)
    embedding_version = models.CharField(max_length=80,blank=True)
    review_status = models.CharField(max_length=15,default='pending',choices=[('pending','Pendente'),('approved','Aprovada'),('rejected','Rejeitada')])
    extraction_method = models.CharField(max_length=40,default='manual')
    updated_at = models.DateTimeField(auto_now=True)
    approved = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    def clean(self):
        if (self.approved or self.review_status=='approved') and self.article_id:
            chunks = self.article.extracted.get('chunks', [])
            source = ' '.join(c['text'] for c in chunks if c['page'] == self.page)
            canonical = lambda s: ' '.join(s.split()).casefold()
            if not source or canonical(self.text) not in canonical(source):
                raise ValidationError('Para aprovar, use um trecho real extraído da página informada. Registre sua interpretação no campo separado.')

    def save(self,*args,**kwargs):
        from django.db import transaction
        with transaction.atomic():
            if self.approved and self.article_id:
                # Do not validate against a source cached before a concurrent edit.
                self.article = ScientificArticle.objects.select_for_update().get(pk=self.article_id)
            return self._save_reviewed(*args, **kwargs)

    def _save_reviewed(self, *args, **kwargs):
        if self.approved:
            self.review_status='approved'
            self.full_clean()
            from . import semantic
            if semantic.available():
                try:
                    self.embedding=semantic.vectors([self.text])[0]; self.embedding_version=semantic.version()
                except Exception:
                    self.embedding=[]; self.embedding_version=''
        elif self.review_status=='approved':
            self.review_status='pending'
        return super().save(*args,**kwargs)


class PlanningRule(models.Model):
    name = models.CharField(max_length=120)
    version = models.PositiveIntegerField(default=1)
    evidence = models.ForeignKey(ScientificEvidence, null=True, blank=True, on_delete=models.PROTECT)
    parameters = models.JSONField(default=dict, help_text='Chaves: difficulty_weight, relevance_weight, review_fraction, break_minutes.')
    active = models.BooleanField(default=False)
    justification = models.TextField()

    def clean(self):
        bounds = {'difficulty_weight': (0, 5), 'relevance_weight': (0, 5), 'review_fraction': (0, .5), 'break_minutes': (0, 30)}
        if not isinstance(self.parameters, dict) or set(self.parameters) - bounds.keys():
            raise ValidationError('Parâmetros de planejamento desconhecidos.')
        for key, value in self.parameters.items():
            if isinstance(value, bool) or not isinstance(value, (float, int)) or not bounds[key][0] <= value <= bounds[key][1]:
                raise ValidationError(f'Valor inválido para {key}.')
        if self.active and self.evidence_id and not self.evidence.approved:
            raise ValidationError('A evidência precisa ser aprovada antes de ativar a regra.')

    def save(self,*args,**kwargs):
        from django.db import transaction
        self.full_clean()
        with transaction.atomic():
            old=type(self).objects.select_for_update().filter(pk=self.pk).first() if self.pk else None
            if old and any(getattr(old,k)!=getattr(self,k) for k in ('parameters','evidence_id','justification','name','active')):
                RuleRevision.objects.get_or_create(rule=old,version=old.version,defaults={'data':{'name':old.name,'parameters':old.parameters,'evidence_id':old.evidence_id,'justification':old.justification,'active':old.active}})
                self.version=max(old.version+1,self.version)
            return super().save(*args,**kwargs)


class RuleRevision(models.Model):
    rule=models.ForeignKey(PlanningRule,on_delete=models.PROTECT,related_name='revisions')
    version=models.PositiveIntegerField()
    data=models.JSONField(default=dict)
    created_at=models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints=[models.UniqueConstraint(fields=['rule','version'],name='agent_rule_revision_unique')]


class InteractionEvidence(models.Model):
    interaction = models.OneToOneField(Interaction, on_delete=models.CASCADE, related_name='evidence')
    stages = models.JSONField(default=list)
    updated_at = models.DateTimeField(auto_now=True)


class AgentAudit(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=100)
    target = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)


class CreditPurchase(models.Model):
    """Append-only manual ledger. Recording this never purchases credits externally."""
    amount_usd = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('.01'))])
    reference = models.CharField(max_length=120, unique=True, help_text='Identificador único da compra já realizada na OpenAI. Não insira credenciais.')
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        from django.db import transaction
        if not self._state.adding:
            raise ValidationError('Compras registradas são imutáveis. Registre novas compras separadamente.')
        with transaction.atomic():
            AgentPolicy.current()
            AgentPolicy.objects.select_for_update().get(pk=1)
            self.full_clean()
            result = super().save(*args, **kwargs)
            AgentAudit.objects.create(actor=self.recorded_by, action='credits.record', target=f'CreditPurchase:{self.pk}')
            return result

    def delete(self, *args, **kwargs):
        raise ValidationError('O histórico cumulativo de créditos não pode ser apagado pelo aplicativo.')

    def __str__(self):
        return f'US$ {self.amount_usd} / {self.reference}'


class BudgetAlert(models.Model):
    threshold = models.PositiveSmallIntegerField(choices=[(p, f'{p}%') for p in (50,80,90,95)])
    credits_usd = models.DecimalField(max_digits=12, decimal_places=2)
    committed_usd = models.DecimalField(max_digits=12, decimal_places=8)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['threshold','credits_usd'], name='agent_financial_alert_once')]
