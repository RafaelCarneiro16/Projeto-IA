import json
from pathlib import Path
import time

from django.core.management.base import BaseCommand, CommandError

from apps.assistant.evaluation import assess, conventional
from apps.assistant.planning import build_schedule, validate_facts


class Command(BaseCommand):
    help='Compara distribuição igualitária e heurística local; aceita sessões LLM previamente geradas, sem inventar resultados nem fazer chamadas pagas.'

    def add_arguments(self,parser):
        parser.add_argument('scenario',type=Path)
        parser.add_argument('--output',type=Path)

    def handle(self,*args,**options):
        scenario=json.loads(options['scenario'].read_text(encoding='utf-8-sig'))
        facts=validate_facts(scenario['facts'])
        from datetime import datetime
        busy=[(datetime.fromisoformat(a),datetime.fromisoformat(b)) for a,b in scenario.get('busy',[])]
        results={}
        start=time.monotonic(); sessions=conventional(scenario)
        results['conventional']={**assess(sessions,scenario),'elapsed_ms':round((time.monotonic()-start)*1000,2),'external_tokens':0,'cost_usd':0}
        start=time.monotonic(); plan=build_schedule(facts,busy)
        results['hybrid_local']={**assess(plan['sessions'],scenario),'elapsed_ms':round((time.monotonic()-start)*1000,2),'external_tokens':0,'cost_usd':0,'warnings':plan['warnings']}
        if 'llm_sessions' in scenario:
            results['llm_only']={**assess(scenario['llm_sessions'],scenario),'elapsed_ms':scenario.get('llm_elapsed_ms'),'external_tokens':scenario.get('llm_tokens'),'cost_usd':scenario.get('llm_cost_usd'),'provenance':scenario.get('llm_provenance','Não informada; verificar antes de usar academicamente.')}
        else:
            results['llm_only']={'status':'not_run','reason':'Requer execução real e registro independente de sessões, modelo, tokens e custos.'}
        result=json.dumps({'scenario':scenario.get('name','Sem nome'),'results':results,'note':'Cenário de teste, sem conclusão de eficácia pedagógica. Qualidade percebida requer avaliação humana cega.'},ensure_ascii=False,indent=2)
        if options['output']:
            options['output'].write_text(result,encoding='utf-8')
        self.stdout.write(result)
