from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.assistant.models import AgentPolicy, ModelPrice


class Command(BaseCommand):
    help='Cria limites conservadores e uma versão de preços padrão verificada em 26/11/2026. Não ativa API nem cria usuários.'

    def handle(self,*args,**options):
        AgentPolicy.current()
        ModelPrice.objects.get_or_create(model='gpt-6-luna',version='2026-11-26-standard-usd-v2',defaults={
            'input_per_million':Decimal('.10'),'cached_per_million':Decimal('.01'),'output_per_million':Decimal('.50'),
            'cache_write_per_million':Decimal('.125'),'cache_write_12h_per_million':Decimal('.25')})
        self.stdout.write('Política e preços preparados. Confirme os preços atuais antes de ativar chamadas externas. https://developers.openai.com/api/docs/models/gpt-6-luna')
