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
            if not key.startswith(("DJANGO_", "DB_", "NEON_"))
        }
        environment.update({
            "DJANGO_READ_DOT_ENV": "False",
            "DJANGO_SETTINGS_MODULE": f"config.settings.{module}",
            "DJANGO_SECRET_KEY": "tests-only-ABCDEFGHIJKLMNOPQRSTUVWXYZ-0123456789-abcdef",
            "DJANGO_ALLOWED_HOSTS": "studyagent.example.com",
            "NEON_DATABASE_URL": "postgresql://test_role:dummy@ep-unit-test.sa-east-1.aws.neon.tech/studyagent?sslmode=require&channel_binding=require",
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
                "settings.DATABASES['default']['OPTIONS']['sslmode'])"
            )],
            cwd=settings.BASE_DIR,
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_production_starts_with_https_and_database_tls(self):
        result = self.run_settings({"DJANGO_DEBUG": "True"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "False True True True require")

    def test_missing_secret_fails_startup(self):
        result = self.run_settings({"DJANGO_SECRET_KEY": None})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_production_rejects_unsafe_configuration(self):
        cases = [
            ({"DJANGO_SECRET_KEY": "short"}, "DJANGO_SECRET_KEY"),
            ({"DJANGO_ALLOWED_HOSTS": "*"}, "DJANGO_ALLOWED_HOSTS"),
            ({"DJANGO_ALLOWED_HOSTS": ""}, "DJANGO_ALLOWED_HOSTS"),
            ({"NEON_DATABASE_URL": ""}, "NEON_DATABASE_URL"),
            ({"NEON_DATABASE_URL": "postgresql://test_role:dummy@ep-unit-test.sa-east-1.aws.neon.tech/studyagent?sslmode=disable"}, "SSL"),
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

    def test_production_preserves_url_tls_and_ignores_legacy_database_variables(self):
        result = self.run_settings({
            "NEON_DATABASE_URL": "postgresql://test_role:dummy@ep-unit-test.sa-east-1.aws.neon.tech/studyagent?sslmode=verify-full&channel_binding=require",
            "DB_SSLMODE": "disable", "DB_NAME": "legacy", "DB_PASSWORD": "",
        })
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.strip().endswith("verify-full"))
