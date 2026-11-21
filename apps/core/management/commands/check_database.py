from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection


class Command(BaseCommand):
    help = "Verifica a conexão com o PostgreSQL usando somente consultas de leitura."

    def add_arguments(self, parser):
        parser.add_argument(
            "--expected-database",
            help="Nome do banco esperado (por padrão, usa DB_NAME).",
        )

    def handle(self, *args, **options):
        try:
            connection.ensure_connection()
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database(), current_user, current_setting('server_version')")
                database, role, version = cursor.fetchone()
        except DatabaseError:
            raise CommandError(
                "Não foi possível conectar ao PostgreSQL. Confira o serviço e as variáveis DB_*; nenhum segredo será exibido."
            ) from None
        expected_database = options["expected_database"] or connection.settings_dict["NAME"]
        if database != expected_database:
            raise CommandError("O nome do banco conectado não corresponde ao destino esperado.")
        self.stdout.write(self.style.SUCCESS("Conexão PostgreSQL confirmada."))
        self.stdout.write(f"Banco: {database}; role: {role}; PostgreSQL: {version}")
        self.stdout.write(
            f"Host: {connection.settings_dict['HOST']}; porta: {connection.settings_dict['PORT']}"
        )
