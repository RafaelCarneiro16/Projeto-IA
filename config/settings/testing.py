"""Explicitly isolated PostgreSQL tests. Never select this for the running app."""

import re
from django.core.exceptions import ImproperlyConfigured
from .development import *  # noqa: F403
from config.environment import env

ISOLATED_TEST_DATABASE = env.str("NEON_ISOLATED_TEST_DATABASE", default="")
if not re.fullmatch(r"studyagent_test_[0-9a-f]{12}", ISOLATED_TEST_DATABASE):
    raise ImproperlyConfigured("Forneça um nome de teste novo no formato studyagent_test_<12 caracteres hexadecimais>.")
DATABASES["default"]["TEST"] = {"NAME": ISOLATED_TEST_DATABASE}
TEST_RUNNER = "config.test_runner.IsolatedNeonRunner"
