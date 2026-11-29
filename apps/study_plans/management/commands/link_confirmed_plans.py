from django.core.management.base import BaseCommand
from apps.assistant.models import PlanProposal
from apps.study_plans.integration import attach_confirmed_proposal

class Command(BaseCommand):
    help='Vincula propostas já confirmadas ao módulo Planos, sem recriar eventos ou chamar IA.'
    def add_arguments(self,parser):parser.add_argument('--apply',action='store_true')
    def handle(self,*args,**options):
        records=PlanProposal.objects.filter(status='confirmed',study_plan__isnull=True)
        self.stdout.write(f'{records.count()} propostas sem plano vinculado.')
        if options['apply']:
            for p in records:attach_confirmed_proposal(p)
            self.stdout.write('Vínculos criados. Eventos existentes preservados.')
