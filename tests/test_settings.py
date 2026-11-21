"""Exercise environment loading and production startup in fresh processes."""

import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase


class EnvironmentSettingsTests(SimpleTestCase):
    def run_settings(self, overrides=None, *, module="production"):
        environment = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith(("DJANGO_", "DB_", "DATABASE_URL"))
        }
        environment.update({
            "DJANGO_READ_DOT_ENV": "False",
            "DJANGO_SETTINGS_MODULE": f"config.settings.{module}",
            "DJANGO_SECRET_KEY": "tests-only-ABCDEFGHIJKLMNOPQRSTUVWXYZ-0123456789-abcdef",
            "DJANGO_ALLOWED_HOSTS": "studyagent.example.com",
            "DB_NAME": "studyagent_test_settings",
            "DB_USER": "test_role",
            "DB_PASSWORD": "test-password",
            "DB_HOST": "127.0.0.1",
            "DB_PORT": "5433",
        })
        for key, value in (overrides or {}).items():
            if value is None:
                environment.pop(key, None)
            else:
                environment[key] = value
        return subprocess.run(
            [sys.executable, "-c", (
                "import django; django.setup(); "
                "from django.conf import settings; "
                "print(settings.DEBUG, settings.SESSION_COOKIE_SECURE, "
                "settings.CSRF_COOKIE_SECURE, settings.SECURE_SSL_REDIRECT, "
                "settings.DATABASES['default']['NAME'], "
                "settings.DATABASES['default']['USER'], "
                "settings.DATABASES['default']['HOST'], "
                "settings.DATABASES['default']['PORT'])"
            )],
            cwd=settings.BASE_DIR,
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_production_starts_with_https_and_local_database_settings(self):
        result = self.run_settings({"DJANGO_DEBUG": "True"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip(),
            "False True True True studyagent_test_settings test_role 127.0.0.1 5433",
        )

    def test_missing_secret_fails_startup(self):
        result = self.run_settings({"DJANGO_SECRET_KEY": None})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_production_rejects_unsafe_configuration(self):
        cases = [
            ({"DJANGO_SECRET_KEY": "short"}, "DJANGO_SECRET_KEY"),
            ({"DJANGO_ALLOWED_HOSTS": "*"}, "DJANGO_ALLOWED_HOSTS"),
            ({"DJANGO_ALLOWED_HOSTS": ""}, "DJANGO_ALLOWED_HOSTS"),
        ]
        for overrides, expected in cases:
            with self.subTest(overrides=list(overrides)):
                result = self.run_settings(overrides)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stderr)

    def test_development_debug_can_be_disabled_from_environment(self):
        result = self.run_settings({"DJANGO_DEBUG": "False"}, module="development")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("False "))

    def test_database_settings_use_db_variables_without_a_remote_url(self):
        result = self.run_settings({
            "DB_NAME": "local_studyagent",
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
            "DATABASE_URL": "postgresql://ignored",
        })
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(
            result.stdout.strip().endswith("local_studyagent test_role localhost 5432")
        )
