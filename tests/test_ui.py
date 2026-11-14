from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.template.loader import get_template


class PublicInterfaceTests(SimpleTestCase):
    def test_sidebar_contains_exactly_four_primary_destinations(self):
        response = self.client.get(reverse("assistant:index"))
        items = response.context["navigation_items"]
        self.assertEqual([item["label"] for item in items], ["Assistente IA", "Minha Agenda", "Meu Semestre", "Planos de Estudo"])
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

    def test_local_storage_controls_do_not_submit_personal_data_by_fallback(self):
        response = self.client.get(reverse("calendar_app:index"))
        self.assertContains(response, "guest-event-form")
        self.assertNotContains(response, 'name="event-title"')
        self.assertContains(response, "vendor/fullcalendar.min.js")
