"""Small, explicitly paid, reproducible acceptance run; financial ledger retained."""
import json
import math
import statistics
import time
import uuid
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone
from django.test.utils import override_settings
from apps.assistant.models import Conversation, Message, Interaction, LLMCall
from apps.assistant.limits import charged_cost
from apps.assistant.orchestrator import run_interaction


class Command(BaseCommand):
    help = 'Validação real pequena da Etapa 1, com teto cumulativo de US$ 0,50; exige autorização explícita.'

    def add_arguments(self, parser):
        parser.add_argument('--confirm-paid-test', action='store_true')
        parser.add_argument('--output', type=Path, default=Path('.cache/hybrid-after-real.json'))
        parser.add_argument('--scenario', choices=['routine_missing','exam_contents','no_pending_confirmation','continuity','routine_action','project','materials','semester','point_move','learning_context','agenda_edits'])
        parser.add_argument('--repeat', type=int, default=1)
        parser.add_argument('--legacy', action='store_true', help='Ablação: usa o roteamento anterior com a política e o provedor atuais.')

    def handle(self, *args, **options):
        if not options['confirm_paid_test']:
            raise CommandError('Requer --confirm-paid-test e autorização financeira explícita.')
        if settings.AGENT_PROVIDER != 'openai' or not settings.AGENT_EXTERNAL_CALLS_ENABLED:
            raise CommandError('O provedor externo precisa estar previamente habilitado e autorizado.')
        if not 1 <= options['repeat'] <= 5: raise CommandError('Use entre uma e cinco repetições.')
        cases = [
            ('routine_missing', ['Trabalho das 7h às 17h. Pode organizar minha rotina?']),
            ('exam_contents', ['Tenho uma prova na quarta-feira. Preciso de um planejamento de limites e derivadas.']),
            ('no_pending_confirmation', ['Pode adicionar tudo.']),
            ('continuity', ['Preciso preparar uma prova de limites e derivadas daqui a 12 dias. Posso estudar sábado das 9h às 12h e domingo das 9h às 11h.', 'Na verdade, só tenho disponibilidade no sábado.', 'Pode adicionar tudo.']),
            ('routine_action', ['Adicione academia na próxima segunda-feira, das 18h às 19h.', 'Pode adicionar tudo.']),
            ('project', ['Tenho que entregar um projeto de programação em 15 dias. Preciso implementar uma API, testar as rotas e preparar uma demonstração. Estimo dez horas. Tenho disponibilidade sábado e domingo das 9h às 12h. Pode planejar?']),
            ('semester', ['Organize meu semestre com as disciplinas e a disponibilidade que já cadastrei.', 'Pode adicionar tudo.']),
            ('point_move', ['Preciso de um plano para limites e derivadas daqui a 12 dias. Posso estudar sábado das 9h às 12h e domingo das 9h às 11h.', 'Pode adicionar tudo.', 'MOVE_SYNTHETIC_SESSION', 'Pode confirmar a alteração.']),
            ('learning_context',['Como devo retomar o conteúdo da minha última aula? Use o que registrei e verifique se há revisão proposta.']),
            ('agenda_edits',['Na próxima terça não vou trabalhar. Retire apenas essa ocorrência.','Pode confirmar apenas essa ocorrência.','Retire as aulas de sexta da minha rotina, de forma permanente; mantenha os outros dias.','Pode confirmar a mudança das aulas.','Altere meu horário de trabalho.']),
        ]
        if options['scenario'] == 'materials':
            cases = [(f'material_{name}', ['Interprete o material anexado, identificando os conhecimentos explícitos e implícitos, métodos e pré-requisitos.',
                'Continue a interpretação da parte ainda não analisada.', 'Continue a interpretação da parte ainda não analisada.']) for name in ('calculus','physics','economics')]
        rows = []
        stamp = uuid.uuid4().hex[:8]
        cases = [case for case in cases for _ in range(options['repeat'])]
        for case_index, (name, messages) in enumerate(cases):
            if options['scenario'] and options['scenario'] != 'materials' and name != options['scenario']: continue
            username = f'hybrid-stage1-{stamp}-{case_index}-{name}'
            user = get_user_model().objects.create_user(username, email=username+'@example.invalid', is_active=False)
            conversation = Conversation.objects.create(user=user, title='Teste sintético Etapa 1: '+name)
            if name=='agenda_edits':
                from apps.calendar_app.models import RoutineCommitment
                from apps.calendar_app.routine_services import save_series
                from datetime import timedelta,time as clock
                for title,kind,start,end in [('Trabalho','work',clock(8),clock(17)),('Aulas','class',clock(19),clock(22))]:
                    save_series(RoutineCommitment(user=user,title=title,kind=kind,weekdays=[0,1,2,3,4],start_time=start,end_time=end,start_date=timezone.localdate(),end_date=timezone.localdate()+timedelta(days=21)))
            if name=='learning_context':
                from apps.calendar_app.models import Event
                from apps.calendar_app.learning import save_reflection
                from datetime import timedelta
                lesson=Event.objects.create(user=user,title='Aula de cálculo',category='class',start=timezone.now()-timedelta(hours=3),end=timezone.now()-timedelta(hours=1))
                save_reflection(user,lesson.pk,{'content':'Limites e continuidade','comprehension':1,'concentration':2,'difficulty':'Dificuldade para distinguir limite e valor da função.','importance':5,'wants_review':True})
            if name == 'semester':
                from apps.academics.models import Semester,Subject
                from apps.planner.models import AvailabilityWindow
                from datetime import timedelta
                term=Semester.objects.create(user=user,name='Semestre sintético',start_date=timezone.localdate(),end_date=timezone.localdate()+timedelta(days=49))
                for subject in ('Cálculo','Física'): Subject.objects.create(user=user,semester=term,name=subject)
                for weekday,start,end in [(1,'19:00','21:00'),(5,'09:00','11:00')]: AvailabilityWindow.objects.create(user=user,weekday=weekday,start_time=start,end_time=end)
            for position, text in enumerate(messages):
                calls = LLMCall.objects.filter(provider='openai', interaction__message__conversation__user__username__startswith='hybrid-stage1-')
                spent = sum((charged_cost(c) for c in calls), Decimal(0))
                remaining = Decimal('.50')-spent
                if remaining <= 0: raise CommandError('Teto cumulativo do experimento atingido.')
                if text == 'MOVE_SYNTHETIC_SESSION':
                    from apps.calendar_app.models import Event
                    from datetime import timedelta,date
                    event=Event.objects.filter(user=user,source='planner').order_by('-start').first()
                    if not event: raise CommandError('O fluxo anterior não criou a sessão sintética.')
                    original=timezone.localdate(event.start)
                    deadline=date.fromisoformat(conversation.context['deadline'])
                    desired=next((original+timedelta(days=n) for n in range(1,8) if (original+timedelta(days=n)).weekday() in (5,6) and original+timedelta(days=n)<=deadline),None)
                    if not desired: raise CommandError('Nenhuma nova data confirmada dentro do prazo sintético.')
                    text=f'Troque somente a sessão "{event.title}" de {original.isoformat()} às {timezone.localtime(event.start):%H:%M} para {desired.isoformat()}. Mantenha todas as outras atividades.'
                from apps.assistant.calendar_actions import pending_reference
                message = Message.objects.create(conversation=conversation, role='user', text=text,payload={'proposal_ref':pending_reference(conversation)})
                if name.startswith('material_') and position == 0:
                    import hashlib
                    from django.core.files import File
                    from apps.assistant.models import Document
                    path = Path('.cache/academic-corpus')/(name.removeprefix('material_')+'.pdf')
                    if not path.exists(): raise CommandError('Corpus local ausente: '+str(path))
                    document = Document(conversation=conversation, name=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), size_bytes=path.stat().st_size)
                    with path.open('rb') as stream: document.file.save(path.name, File(stream))
                    message.documents.add(document)
                interaction = Interaction.objects.create(message=message)
                start = time.monotonic()
                with override_settings(AGENT_HYBRID_DIALOGUE_ENABLED=not options['legacy']):
                    run_interaction(interaction.pk, experiment_cap=remaining)
                elapsed = round((time.monotonic()-start)*1000)
                interaction.refresh_from_db(); conversation.refresh_from_db()
                response = conversation.messages.filter(role='assistant').last().payload
                row = {'scenario': name, 'legacy': options['legacy'], 'message': text, 'status': interaction.status, 'response': response,
                    'duration_ms': elapsed, 'calls': list(interaction.calls.values('component', 'duration_ms', 'input_tokens', 'output_tokens', 'cost_usd')),
                    'steps': list(interaction.steps.values('component', 'status', 'duration_ms'))}
                rows.append(row)
                options['output'].write_text(json.dumps(rows, cls=DjangoJSONEncoder, ensure_ascii=False, indent=2), encoding='utf-8')
                self.stdout.write(f'{name}: {interaction.status}, {elapsed} ms, {response.get("kind")}')
                if name.startswith('material_'):
                    knowledge = conversation.context.get('_material_knowledge', {})
                    if knowledge.get('documents') and all(d.get('text_complete') for d in knowledge['documents']): break
                    if interaction.status in ('limited','unavailable','failed'): break
        durations = sorted(r['duration_ms'] for r in rows)
        self.stdout.write(json.dumps({'n': len(rows), 'median_ms': statistics.median(durations),
            'p95_ms': durations[math.ceil(.95*len(durations))-1], 'output': str(options['output']),
            'note': 'Amostra pequena, uma execução por cenário; sem alegação de eficácia pedagógica.'}))
