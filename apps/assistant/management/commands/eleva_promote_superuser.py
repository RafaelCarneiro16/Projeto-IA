from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.assistant.models import AgentAudit, AgentPolicy


class Command(BaseCommand):
    help = 'Promove uma conta ativa existente, preservando sua senha. Requer acesso ao terminal do servidor.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)
        parser.add_argument('--confirm', action='store_true')

    @transaction.atomic
    def handle(self, *args, **options):
        if not options['confirm']:
            raise CommandError('Revise a conta e repita com --confirm para promover.')
        AgentPolicy.current()
        AgentPolicy.objects.select_for_update().get(pk=1)
        user = get_user_model().objects.select_for_update().filter(username=options['username'], is_active=True).first()
        if not user or not user.has_usable_password():
            raise CommandError('Conta ativa com senha utilizável não encontrada.')
        user.is_staff = user.is_superuser = True
        user.save(update_fields=['is_staff', 'is_superuser'])
        AgentAudit.objects.create(actor=None, action='users.promote_superuser.terminal', target=f'User:{user.pk}')
        self.stdout.write('Conta promovida. Use a senha existente para entrar em /administracao/.')
