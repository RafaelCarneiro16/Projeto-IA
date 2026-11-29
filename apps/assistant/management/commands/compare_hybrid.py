import json
import time
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone
from apps.assistant.dialogue import obj
from apps.assistant.evaluation import assess, conventional
from apps.assistant.limits import charged_cost
from apps.assistant.models import Conversation, Message, Interaction, LLMCall
from apps.assistant.planning import validate_facts, build_schedule
from apps.assistant.providers import complete


class Command(BaseCommand):
    help = 'Comparação exploratória de restrições idênticas; uma chamada real, dentro do teto cumulativo noturno.'

    def add_arguments(self, parser):
        parser.add_argument('--confirm-paid-test', action='store_true')
        parser.add_argument('--output', type=Path, default=Path('.cache/hybrid-comparison.json'))

    def handle(self, *args, **options):
        if not options['confirm_paid_test'] or settings.AGENT_PROVIDER != 'openai' or not settings.AGENT_EXTERNAL_CALLS_ENABLED:
            raise CommandError('Requer autorização financeira, provedor habilitado e --confirm-paid-test.')
        start = timezone.localdate()+timedelta(days=1)
        facts = validate_facts({'objective':'Preparar limites e derivadas', 'start_date':start.isoformat(), 'deadline':(start+timedelta(days=7)).isoformat(),
            'effort_minutes':600, 'topics':[{'name':'Limites','difficulty':2,'relevance':3,'prior':2}, {'name':'Derivadas','difficulty':4,'relevance':5,'prior':1,'prerequisites':['Limites']}],
            'availability':[{'weekday':day,'start':'09:00','end':'11:00'} for day in range(7)]})
        left = timezone.make_aware(datetime.combine(start, datetime.min.time())).replace(hour=9)
        scenario = {'name':'Carga sintética de dez horas com conflito e pré-requisito', 'facts':facts,
            'expected_minutes':{'Limites':240,'Derivadas':360}, 'priority_weights':{'Limites':1,'Derivadas':2},
            'busy':[(left.isoformat(),(left+timedelta(hours=1)).isoformat())], 'daily_limit':120, 'max_session_minutes':50,
            'reference_basis':'Carga sintética independente definida para o teste de restrições; não é estimativa pedagógica validada.'}
        results = {}
        for name, operation in [('conventional',lambda:conventional(scenario)),('hybrid',lambda:build_schedule(facts,[(left,left+timedelta(hours=1))],session_minutes=50,daily_limit=120)['sessions'])]:
            before=time.monotonic(); sessions=operation()
            results[name]={'metrics':assess(sessions,scenario),'sessions':sessions,'elapsed_ms':round((time.monotonic()-before)*1000,2),'tokens':0,'cost_usd':'0'}
        username='hybrid-stage1-comparison-'+uuid.uuid4().hex[:8]
        user=get_user_model().objects.create_user(username,email=username+'@example.invalid',is_active=False)
        chat=Conversation.objects.create(user=user,title='Comparação exploratória Etapa 1')
        interaction=Interaction.objects.create(message=Message.objects.create(conversation=chat,role='user',text='Comparar planejamento exclusivamente LLM com os mesmos dados sintéticos.'),status='processing',started_at=timezone.now(),heartbeat_at=timezone.now())
        spent=sum((charged_cost(c) for c in LLMCall.objects.filter(provider='openai',interaction__message__conversation__user__username__startswith='hybrid-stage1-')),Decimal(0))
        interaction._experiment_cost_cap=Decimal('.50')-spent
        schema=obj({'sessions':{'type':'array','items':obj({'topic':{'type':'string','enum':[t['name'] for t in facts['topics']]},'kind':{'type':'string','enum':['study','review']},'start':{'type':'string'},'end':{'type':'string'}})}})
        context={'task':'Produza SOMENTE uma proposta de cronograma de estudo e revisão, sem executar ações. Use as mesmas restrições dadas: disponibilidade confirmada, horários ocupados, teto diário e tamanho máximo por sessão. Conteúdos dependentes devem vir depois de seus pré-requisitos. O esforço total de 600 minutos é declarado, incluindo revisão. Não prometa aprendizagem. Retorne horários ISO com fuso -03:00. Até 20 sessões, conciso.',
            'facts':facts,'busy':scenario['busy'],'daily_limit':120,'max_session_minutes':50,'timezone':'America/Sao_Paulo'}
        before=time.monotonic()
        try:
            result=complete(interaction,'comparison',context,structured_schema=schema,allow_tools=False)
            sessions=result['sessions']
            results['llm_only']={'metrics':assess(sessions,scenario),'sessions':sessions,'elapsed_ms':round((time.monotonic()-before)*1000,2)}
            Message.objects.create(conversation=chat, role='assistant', text='Comparação exploratória de cronogramas.', payload={'kind':'evaluation','sessions':sessions})
            interaction.status='succeeded'
        except Exception as error:
            results['llm_only']={'status':'failed','error_type':type(error).__name__}; interaction.status='failed'
        interaction.finished_at=timezone.now(); interaction.save(update_fields=['status','finished_at'])
        calls=list(interaction.calls.all())
        results['llm_only'].update(calls=list(interaction.calls.values('model','input_tokens','output_tokens','cost_usd','status')),cost_or_reservation_usd=str(sum((charged_cost(c) for c in calls),Decimal(0))))
        output={'scenario':scenario,'results':results,'limitations':['Um cenário sintético, sem avaliação cega ou eficácia de aprendizagem.','A carga de referência não foi calibrada por disciplina.','Chamadas de interpretação não entram na medição local do escalonador. Não comparar latência do escalonador com a conversa inteira.']}
        options['output'].write_text(json.dumps(output,cls=DjangoJSONEncoder,ensure_ascii=False,indent=2),encoding='utf-8')
        self.stdout.write(str(options['output']))
