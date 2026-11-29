"""Private execution evidence. Never infer model incapacity from an error code."""
import json
import re
from datetime import timedelta
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils import timezone
from .models import InteractionEvidence

CATEGORIES = {1:'Dados ou extração insuficientes',2:'Contexto ou instruções inadequados',
    3:'Falha de interpretação do modelo',4:'Processamento, estado, interface ou persistência',
    5:'Causa mista ou ainda inconclusiva'}


def clean(value):
    if isinstance(value,dict):
        return {key:('[REMOVIDO]' if re.search(r'api.?key|authorization|password|cookie|secret|sessionid',key,re.I) else clean(item)) for key,item in value.items()}
    if isinstance(value,list):return [clean(item) for item in value]
    if isinstance(value,str):return re.sub(r'\bsk-[A-Za-z0-9_-]{12,}', '[CHAVE REMOVIDA]', value)
    return value


@transaction.atomic
def record(interaction,stage,data):
    # Same owner/lifecycle as the conversation, never public chat payload or stdout.
    encoded=json.dumps(clean(data),cls=DjangoJSONEncoder,ensure_ascii=False)
    if len(encoded)>250000:
        data={'omitted':True,'characters':len(encoded),'reason':'evidence_size_limit'}
    else:data=json.loads(encoded)
    evidence,_=InteractionEvidence.objects.get_or_create(interaction_id=interaction.pk)
    evidence=InteractionEvidence.objects.select_for_update().get(pk=evidence.pk)
    evidence.stages=[*evidence.stages,{'stage':stage,'at':timezone.now().isoformat(),'data':data}][-100:]
    evidence.save()
    # Bounded sensitive retention, independent of permanent financial ledger.
    InteractionEvidence.objects.filter(updated_at__lt=timezone.now()-timedelta(days=7)).delete()
    conversation_id=interaction.message.conversation_id
    old=list(InteractionEvidence.objects.filter(interaction__message__conversation_id=conversation_id).order_by('-updated_at').values_list('pk',flat=True)[50:])
    if old:InteractionEvidence.objects.filter(pk__in=old).delete()


def diagnose(interaction,review=None):
    evidence=InteractionEvidence.objects.filter(interaction=interaction).first()
    stages=evidence.stages if evidence else []
    names={s['stage'] for s in stages}
    category=5;certainty='baixa'
    if any(s['stage']=='backend_error' and s['data'].get('exception_type') in ('IntegrityError','OperationalError') for s in stages):
        category=4;certainty='alta quanto à falha de gravação; causa raiz requer reprodução'
    elif any(s['stage']=='retrieval' and s['data'].get('removed') for s in stages):
        category=5;certainty='baixa: houve truncamento, mas isso não prova perda de informação necessária'
    if review:
        required={'category','certainty','expected_interpretation','actual_interpretation','basis','corrections','rechecks'}
        if not isinstance(review,dict) or not required.issubset(review) or type(review['category']) is not int or review['category'] not in CATEGORIES:
            raise ValueError('Revisão deve conter categoria, certeza, interpretação esperada/observada, fundamento, correções e novas verificações.')
        if review['category']==3 and (not {'provider_input','provider_output','validated_interpretation'}.issubset(names) or review.get('inputs_sufficient_and_clear') is not True or review.get('backend_preserved_interpretation') is not True):
            raise ValueError('Atribuição ao modelo exige evidência da entrada/saída, suficiência dos dados e verificação de que o backend preservou a interpretação.')
        category=review['category'];certainty=review['certainty']
    return {'category':category,'cause':CATEGORIES[category],'certainty':certainty,'review':clean(review) if review else None,
        'user_request':interaction.message.text,'available_stages':sorted(names),
        'model_limitation_established':False,
        'missing_checks':[name for name in ('request','provider_input','provider_output','validated_interpretation','backend_result','persisted_result','browser_render') if name not in names],
        'recommendations':[
            {'priority':1,'action':'Conferir entrada, extração e contexto efetivamente enviado, inclusive itens removidos.',
             'verify':'Comparar o dado necessário com provider_input e o material original no mesmo caso.',
             'cost_latency':'Inspeção local sem API; recuperação mais seletiva pode reduzir tokens.', 'limit':'Ausência de evidência não demonstra falha do modelo.'},
            {'priority':2,'action':'Comparar resposta estruturada, validação, resultado persistido e tela; corrigir primeiro o descarte ou estado divergente.',
             'verify':'Reexecutar a mesma resposta como fixture, forçar falha de gravação e repetir confirmação.',
             'cost_latency':'Testes locais sem API; validações adicionam somente processamento local.', 'limit':'Fixture testa processamento, não compreensão real.'},
            {'priority':3,'action':'Se a entrada era suficiente, reproduzir com a mesma rubrica; simplificar instruções, acrescentar exemplos e separar análise de materiais quando necessário.',
             'verify':'Comparar casos representativos antes/depois, incluindo correções e perguntas laterais.',
             'cost_latency':'Nova execução real custa tokens e precisa de autorização; separar etapas pode aumentar chamadas.',
             'limit':'Uma resposta incorreta não estabelece limitação persistente do Luna.'},
            {'priority':4,'action':'Somente após evidência repetida avaliar raciocínio suportado ou outro modelo na etapa problemática, mediante aprovação.',
             'verify':'Mesmos casos, critérios, custo e latência; manter as demais etapas no Luna.',
             'cost_latency':'Pode elevar preço e tempo; nenhuma configuração é alterada pelo diagnóstico.',
             'limit':'Disponibilidade e benefícios ainda precisam ser verificados.'}]}
