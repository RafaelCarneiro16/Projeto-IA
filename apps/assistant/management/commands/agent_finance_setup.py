from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.assistant.models import AgentPolicy, CreditPurchase
from apps.assistant.finance import financial_snapshot


class Command(BaseCommand):
    help = 'Registra uma única vez os US$ 5 iniciais já comprados pelo responsável. Não ativa API e não efetua compra externa.'

    @transaction.atomic
    def handle(self, *args, **options):
        AgentPolicy.current()
        policy = AgentPolicy.objects.select_for_update().get(pk=1)
        purchase, created = CreditPurchase.objects.get_or_create(reference='eleva-initial-prepaid-2026-11-26', defaults={'amount_usd': Decimal('5.00')})
        if purchase.amount_usd != Decimal('5.00'):
            raise CommandError('O registro inicial existente não corresponde ao valor autorizado. Não foi alterado.')
        budget = financial_snapshot(policy)
        self.stdout.write(f"Crédito inicial {'registrado' if created else 'já registrado, sem duplicação'}. Total cumulativo: US$ {budget['credits']:.2f}; margem: US$ {budget['margin']:.2f}; bloqueio: US$ {budget['stop']:.2f}. Sem renovação automática.")
