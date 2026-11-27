import time
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import close_old_connections, connection, transaction
from django.utils import timezone

from apps.assistant.documents import extract_pdf
from apps.assistant.models import AgentPolicy, Interaction, Message, ScientificArticle
from apps.assistant.orchestrator import run_interaction


def process_article(article):
    if not ScientificArticle.objects.filter(pk=article.pk,status='queued').update(status='processing',processing_started_at=timezone.now()):
        return
    cached=ScientificArticle.objects.filter(content_hash=article.content_hash,status__in=['ready','partial']).exclude(pk=article.pk).first() if article.content_hash else None
    parsed = cached.extracted if cached else extract_pdf(article.file.path, AgentPolicy.current())
    if parsed is None:
        ScientificArticle.objects.filter(pk=article.pk).update(status='failed', warning='PDF não interpretável dentro dos limites.')
    else:
        ScientificArticle.objects.filter(pk=article.pk).update(status='partial' if parsed['analysis']['ocr_pages'] else 'ready', extracted=parsed,
            warning='Páginas sem texto precisam de OCR ou revisão visual.' if parsed['analysis']['ocr_pages'] else '')
        article.refresh_from_db()
        from apps.assistant.science import extract_candidates
        extract_candidates(article)


class Command(BaseCommand):
    help = 'Processa mensagens e PDFs da fila durável. Use --once para drenar a fila e sair.'

    def add_arguments(self, parser):
        parser.add_argument('--once', action='store_true')
        parser.add_argument('--recover-stale', action='store_true', help='Marca execuções interrompidas há mais de 15 minutos como falhas, sem repetir chamadas pagas.')

    def handle(self, *args, **options):
        if options['recover_stale']:
            stale = Interaction.objects.filter(status='processing', started_at__lt=timezone.now()-timedelta(minutes=15))
            for interaction in stale:
                Message.objects.create(conversation=interaction.message.conversation, role='assistant', text='O processamento foi interrompido. Reenvie o pedido; chamadas externas anteriores não serão repetidas automaticamente.', payload={'kind': 'error'})
                interaction.status, interaction.reason, interaction.finished_at = 'failed', 'worker_interrupted', timezone.now()
                interaction.save(update_fields=['status', 'reason', 'finished_at'])
            from django.db.models import Q
            ScientificArticle.objects.filter(Q(processing_started_at__lt=timezone.now()-timedelta(minutes=15))|Q(processing_started_at__isnull=True),status='processing').update(status='queued')
        try:
            while True:
                if not connection.in_atomic_block:
                    close_old_connections()
                interaction = Interaction.objects.filter(status='queued').order_by('created_at').first()
                if interaction:
                    run_interaction(interaction.pk)
                    self.stdout.write(f'Interação {interaction.pk} processada.')
                    continue
                article = ScientificArticle.objects.filter(status='queued').order_by('pk').first()
                if article:
                    process_article(article)
                    self.stdout.write(f'Artigo {article.pk} processado; evidências aguardam revisão.')
                    continue
                if options['once']:
                    break
                time.sleep(2)
        except KeyboardInterrupt:
            self.stdout.write('Worker encerrado.')
