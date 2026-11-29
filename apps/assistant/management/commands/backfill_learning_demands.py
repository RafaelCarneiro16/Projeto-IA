from django.core.management.base import BaseCommand
from django.db import transaction
from apps.assistant.models import PlanProposal
from apps.assistant.demands import record_demand,record_event_demand,record_plan_demand
from apps.calendar_app.models import Event
from apps.study_plans.models import StudyPlan


class Command(BaseCommand):
    help='Vincula registros históricos existentes às demandas sem inferir data de conhecimento, início, urgência ou tempo realizado.'
    def add_arguments(self,parser):parser.add_argument('--apply',action='store_true')
    def handle(self,*args,**options):
        counts={'assessments':Event.objects.filter(category__in=['exam','assignment'],learning_demand__isnull=True).count(),
            'proposals':PlanProposal.objects.filter(demand__isnull=True,confirmed_at__isnull=False).count(),
            'plans':StudyPlan.objects.filter(demand__isnull=True).count()}
        self.stdout.write(str(counts))
        if not options['apply']:return
        with transaction.atomic():
            for event in Event.objects.filter(category__in=['exam','assignment'],learning_demand__isnull=True):record_event_demand(event)
            for proposal in PlanProposal.objects.filter(demand__isnull=True,confirmed_at__isnull=False).select_related('conversation','replaces').order_by('created_at'):
                parent=PlanProposal.objects.filter(pk=proposal.replaces_id).first() if proposal.replaces_id else None
                demand=record_demand(proposal.conversation,proposal.data,parent,registered_at=proposal.created_at)
                demand.status='active';demand.save(update_fields=['status','updated_at'])
                proposal.demand=demand;proposal.save(update_fields=['demand'])
                for plan in StudyPlan.objects.filter(source_proposal=proposal,demand__isnull=True):
                    plan.demand=demand;plan.save(update_fields=['demand','updated_at'])
            for plan in StudyPlan.objects.filter(demand__isnull=True):
                plan.demand=record_plan_demand(plan);plan.save(update_fields=['demand','updated_at'])
        self.stdout.write('Vínculos adicionados. Campos históricos desconhecidos permaneceram desconhecidos.')
