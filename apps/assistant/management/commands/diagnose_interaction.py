import json
from pathlib import Path
from django.core.management.base import BaseCommand,CommandError
from apps.assistant.models import Interaction
from apps.assistant.diagnostics import diagnose


class Command(BaseCommand):
    help='Diagnóstico local sem chamadas pagas; evidências privadas exigem exportação explícita.'
    def add_arguments(self,parser):
        parser.add_argument('interaction_id');parser.add_argument('--user',type=int,required=True)
        parser.add_argument('--output',type=Path);parser.add_argument('--include-evidence',action='store_true')
        parser.add_argument('--review',type=Path,help='Anotação explícita segundo a rubrica; não é inferência automática do modelo.')
    def handle(self,*args,**options):
        try:interaction=Interaction.objects.select_related('message').get(pk=options['interaction_id'],message__conversation__user_id=options['user'])
        except Interaction.DoesNotExist:raise CommandError('Interação não encontrada nesta conta.')
        try:report=diagnose(interaction,json.loads(options['review'].read_text(encoding='utf-8')) if options['review'] else None)
        except (ValueError,OSError) as error:raise CommandError(str(error))
        if options['include_evidence']:
            if not options['output']:raise CommandError('Evidências privadas exigem --output; não são impressas no console.')
            report['evidence']=interaction.evidence.stages if hasattr(interaction,'evidence') else []
        if options['output']:options['output'].write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        else:
            report.pop('user_request',None)
            self.stdout.write(json.dumps(report,ensure_ascii=True))
