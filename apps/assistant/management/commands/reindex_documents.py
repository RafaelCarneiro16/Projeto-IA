from django.core.management.base import BaseCommand

from apps.assistant.documents import process_document
from apps.assistant.models import Document,ScientificEvidence
from apps.assistant import semantic


class Command(BaseCommand):
    help='Reprocessa PDFs privados de uma conta e reindexa evidências já aprovadas, inteiramente local e sem LLM.'

    def add_arguments(self,parser):
        parser.add_argument('--user',type=int)
        parser.add_argument('--science',action='store_true')
        parser.add_argument('--force',action='store_true',help='Refaz extração/OCR, inclusive documentos parciais ou falhos.')

    def handle(self,*args,**options):
        if options['user'] is not None:
            for document in Document.objects.filter(conversation__user_id=options['user']):
                if options['force']:
                    process_document(document,force=True)
                else:
                    semantic.index_chunks(list(document.chunks.all()))
                self.stdout.write(f'Documento {document.pk}: operação local concluída.')
        if options['science']:
            for evidence in ScientificEvidence.objects.filter(approved=True):
                evidence.save()
            self.stdout.write('Evidências aprovadas reindexadas localmente.')
