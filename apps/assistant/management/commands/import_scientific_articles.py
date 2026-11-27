import json
import hashlib
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand,CommandError
from django.db import transaction

from apps.assistant.models import ScientificArticle,AgentAudit,AgentPolicy


class Command(BaseCommand):
    help='Importa manifesto JSON de artigos locais, com metadados reais. Apenas enfileira, nunca aprova evidências.'

    def add_arguments(self,parser):
        parser.add_argument('manifest',type=Path)

    @transaction.atomic
    def handle(self,*args,**options):
        manifest=options['manifest'].resolve()
        items=json.loads(manifest.read_text(encoding='utf-8-sig'))
        if not isinstance(items,list): raise CommandError('O manifesto deve ser uma lista de artigos.')
        count=0
        for item in items:
            path=(manifest.parent/item['file']).resolve()
            if not path.is_relative_to(manifest.parent) or path.suffix.lower()!='.pdf' or not path.is_file():
                raise CommandError('Cada PDF deve estar dentro da pasta do manifesto.')
            if path.stat().st_size>AgentPolicy.current().file_mb*1024*1024: raise CommandError('PDF acima do limite de tamanho.')
            with path.open('rb') as stream:
                if stream.read(5)!=b'%PDF-': raise CommandError('Conteúdo incompatível com PDF.')
                stream.seek(0)
                metadata={k:item[k] for k in ('title','citation','authors','year','doi','source_url','category','tags') if k in item}
                digest=hashlib.file_digest(stream,'sha256').hexdigest(); stream.seek(0)
                if ScientificArticle.objects.filter(content_hash=digest,title=metadata.get('title',''),doi=metadata.get('doi','')).exists():
                    continue
                article=ScientificArticle(**metadata)
                article.full_clean(exclude=['file'])
                article.file.save(path.name,File(stream),save=False); article.save()
                AgentAudit.objects.create(actor=None,action='science.import',target=str(article.pk))
                count+=1
        self.stdout.write(f'{count} artigos enfileirados. Execute agent_worker e revise as evidências no admin.')
