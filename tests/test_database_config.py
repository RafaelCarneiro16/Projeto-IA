from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.db import OperationalError
from django.test import SimpleTestCase

from config.security import DatabaseSecretFilter


class DatabaseSecretFilterTests(SimpleTestCase):
    def test_database_url_is_redacted_in_production_reports(self):
        url = "postgresql://local_user:dummy@localhost/studyagent"
        cleaned = DatabaseSecretFilter().cleanse_setting("DATABASE_URL", url)
        self.assertNotIn(url, cleaned)


class DatabaseConnectionCommandTests(SimpleTestCase):
    def check(self, *, database="studyagent", **options):
        with patch("apps.core.management.commands.check_database.connection") as connection:
            connection.settings_dict = {"NAME": "studyagent", "HOST": "localhost", "PORT": 5432}
            cursor = connection.cursor.return_value.__enter__.return_value
            cursor.fetchone.return_value = (database, "test_role", "18.7")
            output = StringIO()
            call_command("check_database", stdout=output, **options)
            return output.getvalue()

    def test_local_postgresql_connection_is_reported(self):
        output = self.check()
        self.assertIn("Conexão PostgreSQL confirmada", output)
        self.assertIn("studyagent", output)

    def test_unexpected_database_is_rejected(self):
        with self.assertRaises(CommandError):
            self.check(database="other_database")

    def test_connection_errors_do_not_include_database_secrets(self):
        with patch("apps.core.management.commands.check_database.connection") as connection:
            connection.ensure_connection.side_effect = OperationalError("password=not-for-output")
            with self.assertRaises(CommandError) as result:
                call_command("check_database", stdout=StringIO())
        self.assertNotIn("not-for-output", str(result.exception))
