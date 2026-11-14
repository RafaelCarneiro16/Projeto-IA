from unittest.mock import patch, MagicMock
from io import StringIO

from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command, CommandError
from django.test import SimpleTestCase, override_settings

from config.database import neon_database
from config.security import DatabaseSecretFilter
from config.test_runner import SharedDatabaseSafeRunner, IsolatedNeonRunner

URL = "postgresql://test_role:dummy@ep-unit-test.sa-east-1.aws.neon.tech/studyagent"


class NeonConfigurationTests(SimpleTestCase):
    def test_security_parameters_are_preserved(self):
        config = neon_database(URL + "?sslmode=verify-full&channel_binding=require&sslrootcert=system&connect_timeout=30")
        self.assertEqual(config["OPTIONS"]["sslmode"], "verify-full")
        self.assertEqual(config["OPTIONS"]["sslrootcert"], "system")
        self.assertEqual(config["OPTIONS"]["channel_binding"], "require")
        self.assertEqual(config["OPTIONS"]["connect_timeout"], 30)
        self.assertEqual(config["NAME"], "studyagent")
        self.assertEqual(config["CONN_MAX_AGE"], 0)
        self.assertTrue(config["CONN_HEALTH_CHECKS"])

    def test_tls_is_required_even_if_the_url_omits_it(self):
        self.assertEqual(neon_database(URL)["OPTIONS"]["sslmode"], "require")

    def test_missing_or_insecure_urls_never_fall_back_to_another_database(self):
        for url in ["", "sqlite:///local.db", URL + "?sslmode=disable", URL.replace("ep-unit-test", "ep-unit-test-pooler"), URL.replace("ep-unit-test.sa-east-1.aws.neon.tech", "localhost")]:
            with self.subTest(case=url.split("?")[-1] if "?" in url else "invalid destination"):
                with self.assertRaises(ImproperlyConfigured):
                    neon_database(url)

    def test_invalid_url_does_not_expose_parser_input_in_error(self):
        with self.assertRaises(ImproperlyConfigured) as result:
            neon_database(URL + "?invalid_parameter=not-a-real-secret")
        self.assertNotIn("not-a-real-secret", str(result.exception))
        self.assertTrue(result.exception.__suppress_context__)

    def test_invalid_connection_limits_are_rejected(self):
        for kwargs in [{"connect_timeout": 0}, {"conn_max_age": -1}]:
            with self.assertRaises(ImproperlyConfigured):
                neon_database(URL, **kwargs)

    def test_database_url_is_redacted_in_production_reports(self):
        cleaned = DatabaseSecretFilter().cleanse_setting("NEON_DATABASE_URL", URL)
        self.assertNotIn(URL, cleaned)

    def test_database_tests_are_blocked_before_any_create_or_drop(self):
        runner = SharedDatabaseSafeRunner(verbosity=0)
        with patch("django.test.runner.DiscoverRunner.setup_databases") as setup:
            with self.assertRaises(ImproperlyConfigured):
                runner.setup_databases(aliases={"default": False})
            setup.assert_not_called()

    def test_database_free_tests_can_run(self):
        runner = SharedDatabaseSafeRunner(verbosity=0)
        with patch("django.test.runner.DiscoverRunner.setup_databases", return_value=[]) as setup:
            self.assertEqual(runner.setup_databases(aliases={}), [])
            setup.assert_called_once()


class NeonConnectionCommandTests(SimpleTestCase):
    def check(self, *, database="studyagent", tls=True, branch="br-test", **options):
        with patch("apps.core.management.commands.check_database.connection") as connection:
            connection.connection.pgconn.ssl_in_use = tls
            connection.settings_dict = {"HOST": "ep-unit-test.sa-east-1.aws.neon.tech"}
            cursor = connection.cursor.return_value.__enter__.return_value
            cursor.fetchone.side_effect = [
                (database, "test_role", "18.7"), (branch, "ep-unit-test"),
            ]
            output = StringIO()
            call_command("check_database", stdout=output, **options)
            return output.getvalue()

    def test_correct_database_endpoint_and_branch_are_accepted(self):
        output = self.check(expected_host="ep-unit-test.sa-east-1.aws.neon.tech", expected_branch_id="br-test")
        self.assertIn("TLS", output)
        self.assertIn("studyagent", output)

    def test_non_tls_connection_is_rejected(self):
        with self.assertRaises(CommandError):
            self.check(tls=False)

    def test_wrong_database_is_rejected(self):
        with self.assertRaises(CommandError):
            self.check(database="neondb")

    def test_wrong_endpoint_is_rejected(self):
        with self.assertRaises(CommandError):
            self.check(expected_host="ep-another.sa-east-1.aws.neon.tech")

    def test_wrong_branch_is_rejected(self):
        with self.assertRaises(CommandError):
            self.check(expected_branch_id="br-production")


class IsolatedRunnerSafetyTests(SimpleTestCase):
    @override_settings(ISOLATED_TEST_DATABASE="studyagent")
    def test_shared_database_name_cannot_be_used_for_isolated_tests(self):
        with patch("django.test.runner.DiscoverRunner.setup_databases") as setup:
            with self.assertRaises(ImproperlyConfigured):
                IsolatedNeonRunner(verbosity=0).setup_databases(aliases={"default": False})
            setup.assert_not_called()

    @override_settings(ISOLATED_TEST_DATABASE="studyagent_test_012345abcdef")
    def test_existing_database_is_never_reused_or_deleted(self):
        connection = MagicMock()
        connection.settings_dict = {"NAME": "studyagent", "TEST": {"NAME": "studyagent_test_012345abcdef"}}
        connection.cursor.return_value.__enter__.return_value.fetchone.return_value = (1,)
        with patch("config.test_runner.connections", {"default": connection}), patch("django.test.runner.DiscoverRunner.setup_databases") as setup:
            with self.assertRaises(ImproperlyConfigured):
                IsolatedNeonRunner(verbosity=0).setup_databases(aliases={"default": False})
            setup.assert_not_called()

    @override_settings(ISOLATED_TEST_DATABASE="studyagent_test_012345abcdef")
    def test_teardown_cannot_drop_shared_database(self):
        runner = IsolatedNeonRunner(verbosity=0)
        runner.created_database = "studyagent_test_012345abcdef"
        connection = MagicMock()
        connection.settings_dict = {"NAME": "studyagent"}
        with patch("django.test.runner.DiscoverRunner.teardown_databases") as teardown:
            with self.assertRaises(ImproperlyConfigured):
                runner.teardown_databases([(connection, "studyagent", True)])
            teardown.assert_not_called()
