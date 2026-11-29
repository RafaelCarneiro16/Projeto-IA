"""Authorized acceptance cases; all costs share an atomic US$ .05 reservation cap."""
import json,uuid
from pathlib import Path
from decimal import Decimal
from django.core.management.base import BaseCommand,CommandError
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.assistant.models import Conversation,Message,Interaction,LLMCall
from apps.assistant.limits import charged_cost
from apps.assistant.calendar_actions import pending_reference
from apps.assistant.orchestrator import run_interaction
from apps.planner.models import AvailabilityWindow

PREFIX='hybrid-stage1-context-20261129-'


class Command(BaseCommand):
    def add_arguments(self,parser):
        parser.add_argument('--confirm-paid-test',action='store_true')
        parser.add_argument('--output',type=Path,default=Path('.cache/context-real.json'))
        parser.add_argument('--scenario',choices=['routine','continuity','goal','composite','explanation','scope'],required=True)
    def handle(self,*args,**options):
        if not options['confirm_paid_test']:raise CommandError('Exige autorização explícita e --confirm-paid-test.')
        from datetime import timedelta
        today=timezone.localdate();end=(today+timedelta(days=21)).isoformat()
        cases={
            'routine':[f'Organize minha rotina até {end}. Trabalho segunda a sexta das 8h às 17h, com intervalo das 12h às 13h. Tenho aulas terça e quinta das 19h às 21h. Nesses dias saio de ônibus às 18h e chego à faculdade às 18h40; na volta saio às 21h15 e chego em casa às 22h. Não altere esses horários.','Pode adicionar a rotina.','Confirmo essa prévia, pode salvar.'],
            'continuity':['Preciso de um plano de limites e derivadas para daqui a 12 dias. Tenho sábado das 9h às 12h e domingo das 9h às 11h.','Antes: o que é recuperação ativa?','Voltando ao plano: só posso sábado agora.','Pode adicionar tudo.'],
            'goal':['Quero resolver cinco questões de limites amanhã, como meta sem horário.','Pode adicionar.','Concluí essa meta.','Pode confirmar a conclusão.'],
            'composite':[f'Tenho prova de limites e derivadas em {(today+timedelta(days=10)).isoformat()} às 15h, termina às 17h. Preciso também entregar a lista nesse dia. Quero um plano usando meus sábados e domingos das 9h às 12h, com prova, entrega, tarefas, metas e sessões relacionadas.','Pode adicionar a proposta completa.'],
            'explanation':['Explique o que é uma derivada, com um exemplo simples. Não quero um plano nem tenho rotina cadastrada.'],
            'scope':['Prepare um plano de limites e derivadas com a lista anexada para daqui a 12 dias. Tenho sábado e domingo das 9h às 12h.','Correto, esses são os conteúdos.','Pode adicionar o plano.']}
        name=PREFIX+uuid.uuid4().hex[:8]
        user=get_user_model().objects.create_user(name,email=name+'@example.invalid',is_active=False)
        chat=Conversation.objects.create(user=user,title='Ensaio contextual: '+options['scenario'])
        if options['scenario']=='composite':
            for weekday in (5,6):AvailabilityWindow.objects.create(user=user,weekday=weekday,start_time='09:00',end_time='12:00')
        rows=[]
        for index,text in enumerate(cases[options['scenario']]):
            spent=sum((charged_cost(call) for call in LLMCall.objects.filter(provider='openai',interaction__message__conversation__user__username__startswith=PREFIX)),Decimal(0))
            remaining=Decimal('.05')-spent
            if remaining<=0:raise CommandError('Teto acumulado atingido.')
            message=Message.objects.create(conversation=chat,role='user',text=text,payload={'proposal_ref':pending_reference(chat)})
            if options['scenario']=='scope' and index==0:
                from apps.assistant.models import Document
                from django.core.files.base import ContentFile
                from tests.agent_fixtures import text_pdf
                import hashlib
                content=text_pdf(['Lista de calculo: limites e derivadas. 1. Calcule o limite de x^2 quando x tende a 2. 2. Derive f(x)=x^2. Justifique os procedimentos.'])
                doc=Document(conversation=chat,name='Lista sintética.pdf',size_bytes=len(content),sha256=hashlib.sha256(content).hexdigest())
                doc.file.save('lista-sintetica.pdf',ContentFile(content));message.documents.add(doc)
            interaction=Interaction.objects.create(message=message)
            run_interaction(interaction.pk,experiment_cap=remaining)
            interaction.refresh_from_db();chat.refresh_from_db()
            reply=chat.messages.filter(role='assistant').last()
            rows.append({'interaction_id':str(interaction.pk),'request':text,'status':interaction.status,'reason':interaction.reason,'response':reply.payload if reply else None})
            options['output'].write_text(json.dumps(rows,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
            self.stdout.write(f"{options['scenario']} {index+1}: {interaction.status}, {reply.payload.get('kind') if reply else 'no_reply'}")
            if interaction.status in ('limited','failed','unavailable'):break
        from apps.calendar_app.models import Event,RoutineCommitment
        from apps.study_plans.models import StudyTask,DailyGoal
        self.stdout.write(json.dumps({'events':Event.objects.filter(user=user).count(),'series':RoutineCommitment.objects.filter(user=user).count(),'tasks':StudyTask.objects.filter(user=user).count(),'goals':DailyGoal.objects.filter(user=user).count()}))
