"""Structured NLP suggestions require explicit user acceptance before planning."""
from django.core.exceptions import ValidationError

from .planning import validate_facts
from .providers import complete

KEYS=('objective','deadline','topics','availability')
FACT_SCHEMA={'type':'object','additionalProperties':False,'required':list(KEYS)+['source_spans'],'properties':{
    'objective':{'type':['string','null']},'deadline':{'type':['string','null']},
    'topics':{'type':['array','null'],'items':{'type':'string'}},
    'availability':{'type':['array','null'],'items':{'type':'object','additionalProperties':False,'required':['weekday','start','end'],'properties':{'weekday':{'type':'integer'},'start':{'type':'string'},'end':{'type':'string'}}}},
    'source_spans':{'type':'object','additionalProperties':False,'required':list(KEYS),'properties':{k:{'type':['string','null']} for k in KEYS}}}}


def suggest_facts(interaction,text):
    result=complete(interaction,'interpretation',{'task':'Extraia somente informações explicitamente presentes na mensagem. Datas ISO e dias 0=segunda..6=domingo. Para cada valor, source_spans deve copiar literalmente o trecho que o fundamenta. Não invente horários, prazos ou conteúdos; use null se ausente. São sugestões a confirmar pelo usuário.','message':text},
        structured_schema=FACT_SCHEMA,max_output_tokens=450,allow_tools=False)
    values={}
    spans=result.get('source_spans')
    if not isinstance(spans,dict): return {}
    for key in KEYS:
        value=result.get(key); span=spans.get(key)
        if value is not None and isinstance(span,str) and span.strip() and span.casefold() in text.casefold():
            values[key]=value
    try:
        return validate_facts(values)
    except ValidationError:
        return {}
