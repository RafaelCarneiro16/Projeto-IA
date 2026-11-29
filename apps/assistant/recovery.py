"""No paid retries: expired jobs become terminal and preserve uncertain charges."""
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import Interaction, Message, Document


def recover_stale():
    age = max(300, settings.AGENT_PDF_TIMEOUT+60, settings.AGENT_API_TIMEOUT+60)
    cutoff = timezone.now()-timedelta(seconds=age)
    count = 0
    with transaction.atomic():
        jobs = Interaction.objects.select_for_update(skip_locked=True).filter(status='processing').filter(
            Q(heartbeat_at__lt=cutoff) | Q(heartbeat_at__isnull=True, started_at__lt=cutoff))
        for job in jobs:
            text = 'O processamento foi interrompido. Suas informações foram preservadas. Reenvie o pedido quando quiser continuar.'
            Message.objects.create(conversation=job.message.conversation, role='assistant', text=text, payload={'kind':'error', 'text':text})
            job.status, job.reason, job.finished_at = 'failed', 'worker_interrupted', timezone.now()
            job.save(update_fields=['status', 'reason', 'finished_at'])
            job.message.documents.filter(status='processing').update(status='failed', phase='failed', warning='Processamento interrompido; solicite uma nova tentativa.')
            count += 1
    return count
