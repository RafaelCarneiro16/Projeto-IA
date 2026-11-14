from django.core.exceptions import ImproperlyConfigured
from django.test.runner import DiscoverRunner
from django.conf import settings
from django.db import connections
import re


class SharedDatabaseSafeRunner(DiscoverRunner):
    """Allow database-free tests; never create or drop the shared Neon database."""

    def setup_databases(self, **kwargs):
        if kwargs.get("aliases") is None or kwargs["aliases"]:
            raise ImproperlyConfigured(
                "Testes com banco estão bloqueados no Neon compartilhado. "
                "Execute apenas os testes sem banco documentados no README. "
                "Testes de escrita exigem um ambiente isolado autorizado."
            )
        return super().setup_databases(**kwargs)


class IsolatedNeonRunner(DiscoverRunner):
    """Create a fresh, explicitly named database; never reuse or drop a shared one."""

    def setup_databases(self, **kwargs):
        if not kwargs.get("aliases"):
            return super().setup_databases(**kwargs)
        if self.parallel > 1:
            raise ImproperlyConfigured("Execução paralela não permitida neste runner isolado.")
        name = getattr(settings, "ISOLATED_TEST_DATABASE", "")
        connection = connections["default"]
        if not re.fullmatch(r"studyagent_test_[0-9a-f]{12}", name) or name == connection.settings_dict["NAME"]:
            raise ImproperlyConfigured("Destino isolado inválido. Nenhum banco será criado ou excluído.")
        if self.keepdb:
            raise ImproperlyConfigured("Reutilização de banco não permitida neste runner isolado.")
        if connection.settings_dict.get("TEST", {}).get("NAME") != name:
            raise ImproperlyConfigured("O nome de teste diverge do destino isolado.")
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", [name])
            if cursor.fetchone():
                raise ImproperlyConfigured("O banco de teste já existe. Escolha outro nome; não será removido.")
        result = super().setup_databases(**kwargs)
        self.created_database = name
        return result

    def teardown_databases(self, old_config, **kwargs):
        name = getattr(self, "created_database", None)
        if old_config and (not name or name != getattr(settings, "ISOLATED_TEST_DATABASE", None)):
            raise ImproperlyConfigured("Limpeza recusada: banco não pertence a esta execução.")
        for connection, old_name, destroy in old_config:
            if destroy and connection.settings_dict["NAME"] != name:
                raise ImproperlyConfigured("Limpeza recusada: conexão não aponta ao banco isolado criado.")
        return super().teardown_databases(old_config, **kwargs)
