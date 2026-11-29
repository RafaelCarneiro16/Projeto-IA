from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.template.loader import get_template
from apps.core.templatetags.appearance import versioned_static
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


class PublicInterfaceTests(SimpleTestCase):
    def test_appearance_assets_change_url_when_content_changes(self):
        with TemporaryDirectory() as directory:
            asset = Path(directory) / "theme.js"
            asset.write_text("old whitelist", encoding="utf-8")
            with patch("apps.core.templatetags.appearance.finders.find", return_value=str(asset)):
                old_url = versioned_static("js/theme-init.js")
                self.assertEqual(old_url, versioned_static("js/theme-init.js"))
                asset.write_text("new registry-based validation", encoding="utf-8")
                self.assertNotEqual(old_url, versioned_static("js/theme-init.js"))

    def test_theme_assets_have_cache_busting_urls(self):
        text = self.client.get(reverse("accounts:settings")).content.decode()
        for asset in ("js/theme-init.js", "js/app.js", "css/app.css", "themes/new-horizon.css"):
            self.assertContainsAssetVersion(text, asset)

    def assertContainsAssetVersion(self, text, asset):
        self.assertIn(versioned_static(asset), text)
        self.assertIn(f"{asset}?v=", text)

    def test_sidebar_contains_five_primary_destinations_with_home_first(self):
        response = self.client.get(reverse("assistant:index"))
        items = response.context["navigation_items"]
        self.assertEqual([item["label"] for item in items], ["Início", "Assistente IA", "Minha Agenda", "Meu Semestre", "Planos de Estudo"])
        self.assertEqual(sum(item["active"] for item in items), 1)

    def test_theme_initialization_precedes_stylesheet(self):
        text = self.client.get(reverse("accounts:settings")).content.decode()
        self.assertLess(text.index("js/theme-init.js"), text.index("css/app.css"))
        for value in ("light", "dark", "system"):
            self.assertIn(f'value="{value}"', text)

    def test_custom_not_found_page_works_without_database(self):
        with override_settings(DEBUG=False):
            response = self.client.get("/pagina-inexistente/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Não encontramos esta página", status_code=404)

    def test_error_templates_exist(self):
        for name in ("403.html", "404.html", "500.html"):
            self.assertIsNotNone(get_template(name))

    def test_standalone_server_error_preserves_registered_appearance_without_database(self):
        text = get_template("500.html").render({})
        self.assertIn('id="appearance-registry"', text)
        self.assertIn('themes/new-horizon.css', text)
        self.assertLess(text.index("js/theme-init.js"), text.index("css/app.css"))

    def test_local_storage_controls_do_not_submit_personal_data_by_fallback(self):
        response = self.client.get(reverse("calendar_app:index"))
        self.assertContains(response, "guest-event-form")
        self.assertNotContains(response, 'name="event-title"')
        self.assertContains(response, "vendor/fullcalendar.min.js")
