from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse

PUBLIC_PAGES = [
    "core:index", "assistant:index", "calendar_app:index", "academics:index",
    "study_plans:index", "accounts:login", "accounts:signup",
]


class AnonymousAccessTests(SimpleTestCase):
    def test_public_pages_render_without_a_database_or_guest_session(self):
        for name in PUBLIC_PAGES:
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("sessionid", response.cookies)

    def test_profile_requires_login_even_with_forged_user_id(self):
        response = self.client.get(reverse("accounts:profile"), {"user_id": "1"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login") + "?next="))

    def test_conversation_attempt_requires_login_in_backend(self):
        response = self.client.post(reverse("assistant:start_conversation"), {"user_id": "1", "message": "hello"})
        self.assertRedirects(response, reverse("accounts:login"))

    def test_conversation_attempt_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse("assistant:start_conversation"), {}).status_code, 403)

    def test_public_organization_pages_do_not_accept_server_side_writes(self):
        for name in ["calendar_app:index", "academics:index", "study_plans:index"]:
            with self.subTest(name=name):
                self.assertEqual(self.client.post(reverse(name), {"notes": "not uploaded"}).status_code, 405)

    def test_settings_are_public_but_account_preferences_and_creation_require_login(self):
        self.assertEqual(self.client.get(reverse("accounts:settings")).status_code, 200)
        for name in ("accounts:settings", "academics:semester_create", "academics:subject_create", "academics:assessment_create", "calendar_app:event_create", "study_plans:plan_create", "study_plans:task_create"):
            with self.subTest(name=name):
                self.assertEqual(self.client.post(reverse(name), {}).status_code, 302)


class PrivateDataTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.first = User.objects.create_user("first", "private-first@example.com", "test-password-837!")
        cls.second = User.objects.create_user("second", "private-second@example.com", "test-password-837!")

    def test_profile_only_uses_session_identity(self):
        for current, other in [(self.first, self.second), (self.second, self.first)]:
            self.client.force_login(current)
            response = self.client.get(reverse("accounts:profile"), {"user_id": other.pk})
            self.assertContains(response, current.email)
            self.assertNotContains(response, other.email)
            self.assertIn("no-store", response.headers["Cache-Control"])

    def test_other_users_have_no_public_profile_route(self):
        self.client.force_login(self.first)
        self.assertEqual(self.client.get(f"/contas/perfil/{self.second.pk}/").status_code, 404)

    def test_public_pages_do_not_disclose_private_identity(self):
        for logged_in in [False, True]:
            if logged_in:
                self.client.force_login(self.first)
            for name in PUBLIC_PAGES[:5]:
                with self.subTest(logged_in=logged_in, name=name):
                    response = self.client.get(reverse(name))
                    self.assertEqual(response.status_code, 200)
                    self.assertNotContains(response, self.second.email)
                    self.assertNotContains(response, self.first.email)

    def test_ai_boundary_is_disabled_after_authentication(self):
        self.client.force_login(self.first)
        self.assertEqual(self.client.get(reverse("assistant:start_conversation")).status_code, 405)
        response = self.client.post(reverse("assistant:start_conversation"), {"message": "test"})
        self.assertEqual(response.status_code, 501)
        self.assertIn("ainda não", response.json()["detail"])

    def test_non_staff_cannot_access_admin(self):
        self.client.force_login(self.first)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)
