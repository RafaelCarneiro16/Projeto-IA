from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from django.urls import reverse


class BootstrapTests(SimpleTestCase):
    def test_home_renders_shared_layout_without_database_access(self):
        response = self.client.get(reverse("core:index"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "layouts/base.html")
        self.assertContains(response, 'lang="pt-BR"')
        self.assertContains(response, "ELEVA")

    def test_liveness_is_explicitly_not_database_readiness(self):
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_health_rejects_mutations(self):
        self.assertEqual(self.client.post(reverse("core:health")).status_code, 405)

    def test_unknown_route_is_not_available(self):
        self.assertEqual(self.client.get("/rota-inexistente/").status_code, 404)

    def test_project_uses_postgresql_and_custom_user(self):
        self.assertEqual(settings.DATABASES["default"]["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(get_user_model()._meta.label, "accounts.User")

    def test_user_password_is_hashed_without_persisting_data(self):
        user = get_user_model()(username="estudante", email="estudante@example.com")
        user.set_password("Senha-de-teste-836!")
        self.assertNotEqual(user.password, "Senha-de-teste-836!")
        self.assertTrue(user.check_password("Senha-de-teste-836!"))
