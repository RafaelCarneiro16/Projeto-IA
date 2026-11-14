from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection


class Command(BaseCommand):
    help = "Verifica TLS, banco e endpoint Neon usando somente consultas de leitura."

    def add_arguments(self, parser):
        parser.add_argument("--expected-database", default="studyagent")
        parser.add_argument("--expected-host", help="Hostname conferido no painel para a branch desejada.")
        parser.add_argument("--expected-branch-id", help="ID da branch conferida no painel Neon.")

    def handle(self, *args, **options):
        try:
            connection.ensure_connection()
            if not connection.connection.pgconn.ssl_in_use:
                raise CommandError("A conexão cliente/Neon não está protegida por TLS.")
            host = connection.settings_dict["HOST"]
            if options["expected_host"] and host != options["expected_host"]:
                raise CommandError("O endpoint não corresponde ao hostname esperado. Migrações não autorizadas.")
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database(), current_user, current_setting('server_version')")
                database, role, version = cursor.fetchone()
                cursor.execute("SELECT current_setting('neon.branch_id', true), current_setting('neon.endpoint_id', true)")
                branch_id, endpoint_id = cursor.fetchone()
        except DatabaseError:
            raise CommandError(
                "Não foi possível conectar ao Neon. Confira a URL e a senha no .env; nenhum segredo será exibido."
            ) from None
        if database != options["expected_database"]:
            raise CommandError("O nome do banco conectado não corresponde ao destino esperado.")
        if options["expected_branch_id"] and branch_id != options["expected_branch_id"]:
            raise CommandError("O ID da branch não corresponde ao destino esperado. Migrações não autorizadas.")
        self.stdout.write(self.style.SUCCESS("Conexão TLS cliente/Neon confirmada."))
        self.stdout.write(f"Banco: {database}; role: {role}; PostgreSQL: {version}")
        self.stdout.write(f"Endpoint direto (sem credenciais): {host}")
        self.stdout.write(f"ID da branch informado pelo servidor: {branch_id or 'não disponível'}")
        self.stdout.write(f"ID do endpoint informado pelo servidor: {endpoint_id or 'não disponível'}")
        self.stdout.write("O hostname deve ser associado à branch no painel; o nome do banco não comprova essa associação.")
