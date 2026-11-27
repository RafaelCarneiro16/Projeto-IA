from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.assistant.models import Conversation, Interaction, Message
from apps.assistant.providers import complete, ensure_external_enabled, ProviderUnavailable
from apps.assistant.limits import LimitReached
from django.conf import settings
from django.utils import timezone
import time


class Command(BaseCommand):
    help='Executa uma consulta acadêmica pelo gateway e registra o consumo. Pode gerar cobrança se AGENT_PROVIDER=openai.'

    def add_arguments(self,parser):
        parser.add_argument('--user',required=True,type=int)
        parser.add_argument('--confirm-paid-test',action='store_true',help='Confirma expressamente uma única chamada de até 96 tokens de saída, sem ferramentas.')

    def handle(self,*args,**options):
        if not options['confirm_paid_test']:
            raise CommandError('É necessária confirmação explícita: --confirm-paid-test. Não houve chamada externa.')
        if settings.AGENT_PROVIDER != 'openai':
            raise CommandError('Configure AGENT_PROVIDER=openai após a autorização para o teste.')
        try:
            ensure_external_enabled()
        except ProviderUnavailable as error:
            raise CommandError(str(error)) from None
        user=get_user_model().objects.filter(pk=options['user'],is_active=True).first()
        if not user: raise CommandError('Usuário ativo não encontrado.')
        conversation=Conversation.objects.create(user=user,title='Verificação explícita do gateway')
        interaction=Interaction.objects.create(message=Message.objects.create(conversation=conversation,role='user',text='Explique em uma frase o que é recuperação ativa no estudo.'))
        started=time.monotonic(); interaction.started_at=timezone.now()
        failure=None
        try:
            result = complete(interaction,'probe',{'message':'Explique em uma frase curta o que é recuperação ativa no estudo.'},max_output_tokens=96,allow_tools=False)
            Message.objects.create(conversation=conversation,role='assistant',text=result['text'],payload={'kind':'message'})
            interaction.status='succeeded'
        except (ProviderUnavailable, LimitReached) as error:
            interaction.status='failed'
            interaction.reason=getattr(error,'code','consumption_limit')
            failure=str(error)
        interaction.components=['probe']; interaction.finished_at=timezone.now()
        interaction.duration_ms=int((time.monotonic()-started)*1000)
        interaction.save(update_fields=['status','reason','components','started_at','finished_at','duration_ms'])
        self.stdout.write(f'Interação: {interaction.pk}; status: {interaction.status}; chamadas: {interaction.calls.count()}')
        for call in interaction.calls.all():
            self.stdout.write(f'{call.provider}/{call.model}: entrada={call.input_tokens}; saída={call.output_tokens}; custo estimado USD={call.cost_usd}')
        if failure:
            raise CommandError(failure)
