"""Appearance registry, account persistence, and optional isolated browser QA."""
import json
import os
from pathlib import Path
import subprocess
import unittest

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.forms import PreferencesForm
from apps.accounts.models import StudentProfile
from apps.core.themes import theme_choices, theme_registry


class ThemePreferencesTests(TestCase):
    def test_registry_drives_both_selectors_and_account_persistence(self):
        user = get_user_model().objects.create_user("theme-test", "theme@example.com", "test-password")
        profile = StudentProfile.objects.create(user=user)
        form = PreferencesForm(data={"education_level": "unspecified", "study_goal": "",
            "preferred_study_minutes": 25, "theme": "new-horizon"}, instance=profile)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        profile.refresh_from_db()
        self.assertEqual(profile.theme, "new-horizon")
        self.client.force_login(user)
        response = self.client.post(reverse("accounts:settings"), form.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.session["account_theme"], "new-horizon")
        for value, label in theme_choices():
            self.assertContains(response, f'value="{value}"')
        self.assertEqual(list(form.fields["theme"].choices), theme_choices())

    def test_new_registry_entry_requires_no_shared_component_changes(self):
        additional = {"id": "test-theme", "label": "Test theme", "icon": "sun", "css": "themes/test.css"}
        registry = theme_registry()
        registry.append(additional)
        try:
            response = self.client.get(reverse("accounts:settings"))
            self.assertContains(response, 'value="test-theme"')
            self.assertContains(response, 'themes/test.css')
            self.assertIn(("test-theme", "Test theme"), list(PreferencesForm().fields["theme"].choices))
        finally:
            registry.remove(additional)

    def test_registered_assets_exist_and_shared_components_are_theme_agnostic(self):
        for theme in theme_registry():
            if "css" in theme:
                self.assertTrue(Path("static", theme["css"]).is_file())
                self.assertTrue(Path("static", theme["favicon"]).is_file())
        for path in ["assets/css/components.css", "templates/components/brand_logo.html", "templates/components/brand_symbol.html"]:
            self.assertNotIn('data-theme="', Path(path).read_text(encoding="utf-8"))
            self.assertNotIn('new-horizon', Path(path).read_text(encoding="utf-8"))


@unittest.skipUnless(os.environ.get("RUN_THEME_BROWSER") == "1", "Set RUN_THEME_BROWSER=1 for Chrome validation.")
@override_settings(AGENT_PROVIDER="local", AGENT_EXTERNAL_CALLS_ENABLED=False)
class ThemeBrowserTests(StaticLiveServerTestCase):
    def test_themes_in_real_browser(self):
        user = get_user_model().objects.create_user("theme-browser", "theme-browser@example.com", "test-password")
        user.is_staff = True
        user.is_superuser = True
        user.save()
        StudentProfile.objects.create(user=user)
        self.client.force_login(user)
        routes = {"settings": reverse("accounts:settings"), "pages": [reverse(name) for name in (
            "assistant:index", "calendar_app:index", "academics:index", "study_plans:index",
            "accounts:profile", "accounts:settings", "accounts:login", "accounts:signup", "assistant:dashboard",
        )]}
        environment = os.environ.copy()
        environment.update(AGENT_TEST_BASE=self.live_server_url,
            AGENT_TEST_SESSION=self.client.cookies["sessionid"].value,
            AGENT_TEST_CHROME=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            THEME_TEST_ROUTES=json.dumps(routes))
        result = subprocess.run(["node", "scripts/theme-browser-smoke.mjs"], env=environment,
            capture_output=True, text=True, timeout=150)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
