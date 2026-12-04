"""Small persisted dialogue state and versioned answers, shared by text and cards."""
import uuid
from django.core.exceptions import ValidationError
from .planning import validate_facts


def update(conversation,result,facts,*,answered=False):
    previous=conversation.context.get('_flow',{})
    transition=result.get('transition') or 'continue'
    if transition=='side_question':return
    flow={**previous,'version':previous.get('version',0)+1,
        'objective':conversation.context.get('objective'), 'stage':'collecting' if result['questions'] else 'interpreted',
        'pending_questions':result['questions'],'secondary_objectives':result.get('secondary_objectives') or previous.get('secondary_objectives',[])}
    flow.pop('card',None)
    card=result.get('interaction_card')
    if not answered and not result['questions'] and previous.get('stage')=='collecting' and not facts:
        flow={**previous,'stage':previous['stage']}
    if card and result['questions']:
        validate_card(card)
        flow['card']={**card,'id':str(uuid.uuid4()),'version':flow['version']}
    elif result['questions']:
        missing=next((key for key in ('objective','deadline','topics','availability') if not conversation.context.get(key)),None) if set(result['intents'])&{'planning','replan'} else None
        kind={'deadline':'date','availability':'availability'}.get(missing,'text')
        flow['card']={'id':str(uuid.uuid4()),'version':flow['version'],'kind':kind,'field':missing or 'answer',
            'prompt':result['questions'][0],'options':[]}
    conversation.context={**conversation.context,'_flow':flow}
    conversation.save(update_fields=['context','updated_at'])


def validate_card(card):
    if not isinstance(card,dict) or card.get('kind') not in ('single','multiple','date','availability','mastery','text'):
        raise ValidationError('Formato de pergunta inválido.')
    if card.get('field') not in ('objective','deadline','topics','availability','mastery','answer'):
        raise ValidationError('Campo de pergunta inválido.')
    if not isinstance(card.get('prompt'),str) or len(card['prompt'])>500:
        raise ValidationError('Pergunta inválida.')
    if not isinstance(card.get('options'),list) or len(card['options'])>30 or any(not isinstance(o,str) or len(o)>180 for o in card['options']):
        raise ValidationError('Opções inválidas.')
    if card['kind']=='date' and card['field']!='deadline' or card['kind']=='availability' and card['field']!='availability' or card['kind']=='mastery' and card['field']!='mastery':
        raise ValidationError('Tipo e finalidade da pergunta incompatíveis.')


def answer(conversation,reference,value):
    if not isinstance(reference,dict) or set(reference)!={'id','version'} or type(reference['version']) is not int:
        raise ValidationError('Referência de pergunta inválida.')
    card=conversation.context.get('_flow',{}).get('card')
    if not card or reference!={'id':card['id'],'version':card['version']}:
        raise ValidationError('Esta pergunta foi atualizada. Confira a etapa atual da conversa.')
    field=card['field']
    if field=='mastery':
        if not isinstance(value,dict) or set(value)-set(card['options']):raise ValidationError('Conteúdo desconhecido.')
        topics=[]
        for topic in conversation.context.get('topics',[]):
            topic=dict(topic)
            if topic['name'] in value:
                prior=value[topic['name']]
                if type(prior) is not int or not 0<=prior<=5:raise ValidationError('Use domínio de zero a cinco.')
                topic['prior']=prior;topic['provided_fields']=list(set(topic.get('provided_fields',[]))|{'prior'})
            topics.append(topic)
        return validate_facts({'topics':topics})
    if card['kind'] in ('single','multiple'):
        values=value if isinstance(value,list) else [value]
        if not values or any(v not in card['options'] for v in values) or card['kind']=='single' and len(values)!=1:
            raise ValidationError('Selecione as opções apresentadas ou responda pelo chat.')
        if field=='topics':value=values
        elif card['kind']=='single':value=values[0]
    if field=='answer':return {}
    if field == 'topics' and card['kind'] == 'text' and isinstance(value, str):
        value = [topic.strip() for topic in value.replace('\n', ',').split(',') if topic.strip()]
    return validate_facts({field:value})


def decorate(conversation,response):
    flow=conversation.context.get('_flow',{})
    if response.get('kind') in ('proposal','calendar_proposal'):
        flow={**flow,'stage':'proposed','version':flow.get('version',0)+1}
        flow['proposal_ref']=({'id':response['proposal_id'],'version':1,'type':'plan'} if response['kind']=='proposal' else
            {key:response['calendar_proposal'][key] for key in ('id','version','type')})
        flow.pop('card',None)
        conversation.context['_flow']=flow;conversation.save(update_fields=['context','updated_at'])
    if response.get('kind')=='questions' and not flow.get('card') and response.get('missing'):
        field=response['missing'][0]
        card={'id':str(uuid.uuid4()),'version':flow.get('version',0)+1,'field':field,
            'kind':{'deadline':'date','availability':'availability'}.get(field,'text'),
            'prompt':response['text'],'options':[]}
        flow={**flow,'stage':'collecting','version':card['version'],'card':card}
        conversation.context['_flow']=flow;conversation.save(update_fields=['context','updated_at'])
    if response.get('kind')=='questions' and flow.get('card'):response['interaction_card']=flow['card']
    return response
