from django.conf import settings
from django.core.management.base import BaseCommand

from apps.assistant.finance import financial_snapshot
from apps.assistant.models import ModelPrice,AgentPolicy


class Command(BaseCommand):
    help='Verificação local sem rede, sem exibir segredos e sem fazer chamadas pagas.'

    def handle(self,*args,**options):
        budget=financial_snapshot()
        model=AgentPolicy.current().selected_model or settings.AGENT_MODEL
        price=ModelPrice.objects.filter(model=model).order_by('-created_at','-pk').first()
        self.stdout.write(f'Modelo: {model}; provedor: {settings.AGENT_PROVIDER}')
        self.stdout.write(f'Chave preenchida: {bool(settings.OPENAI_API_KEY.strip())}; chamadas pagas habilitadas: {settings.AGENT_EXTERNAL_CALLS_ENABLED}')
        self.stdout.write(f"Créditos cumulativos: US$ {budget['credits']:.2f}; bloqueio preventivo: US$ {budget['stop']:.2f}; margem: US$ {budget['margin']:.2f}")
        self.stdout.write(f"Consumido estimado: US$ {budget['consumed']:.8f}; reservas: US$ {budget['reserved']:.8f}; disponível autorizado: US$ {budget['available']:.8f}")
        self.stdout.write(f'Versão de preços: {price.version if price else "AUSENTE"}')
        self.stdout.write('Renovação/recarga automática: inexistente no aplicativo. Esta verificação não fez chamadas à API.')
