from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import StudentProfile

User = get_user_model()
PASSWORD = "StudyAgent-tests-9274!"


class AccountTests(TestCase):
    def registration(self, **changes):
        data = {
            "first_name": "Ana", "last_name": "Silva", "username": "ana",
            "email": "Ana@Example.com", "password1": PASSWORD, "password2": PASSWORD,
        }
        data.update(changes)
        return self.client.post(reverse("accounts:signup"), data)

    def test_signup_persists_hashed_user_and_profile_then_logs_in(self):
        response = self.registration()
        self.assertRedirects(response, reverse("assistant:index"))
        user = User.objects.get(username="ana")
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Ana")
        self.assertEqual(user.email, "ana@example.com")
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))
        profile = StudentProfile.objects.get(user=user)
        self.assertEqual(profile.theme, "system")
        self.assertEqual(profile.education_level, "unspecified")

    def test_signup_rejects_invalid_email_weak_or_mismatched_passwords(self):
        for changes in [
            {"email": "invalid"}, {"password1": "123", "password2": "123"},
            {"password2": "different"}, {"first_name": ""},
        ]:
            with self.subTest(changes=list(changes)):
                response = self.registration(**changes)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors)
                self.assertFalse(User.objects.exists())

    def test_duplicate_email_is_rejected_case_insensitively(self):
        self.registration()
        self.client.logout()
        response = self.registration(username="another", email="ANA@example.com")
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_database_also_enforces_case_insensitive_email(self):
        User.objects.create_user("first", "first@example.com", PASSWORD)
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("second", "FIRST@example.com", PASSWORD)

    def test_registration_rolls_back_if_profile_creation_fails(self):
        with patch("apps.accounts.services.StudentProfile.objects.create", side_effect=IntegrityError):
            response = self.registration()
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.exists())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_persists_session_and_logout_removes_access(self):
        user = User.objects.create_user("ana", "ana@example.com", PASSWORD)
        response = self.client.post(reverse("accounts:login"), {"username": "ana", "password": PASSWORD})
        self.assertRedirects(response, reverse("assistant:index"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.post(reverse("accounts:logout")), reverse("core:index"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 302)

    def test_invalid_password_and_inactive_user_cannot_login(self):
        user = User.objects.create_user("ana", "ana@example.com", PASSWORD)
        for password, active in [("wrong", True), (PASSWORD, False)]:
            user.is_active = active
            user.save(update_fields=["is_active"])
            response = self.client.post(reverse("accounts:login"), {"username": "ana", "password": password})
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_rejects_external_redirect(self):
        User.objects.create_user("ana", "ana@example.com", PASSWORD)
        response = self.client.post(reverse("accounts:login"), {
            "username": "ana", "password": PASSWORD, "next": "https://untrusted.example/",
        })
        self.assertRedirects(response, reverse("assistant:index"))

    def test_login_honors_internal_redirect(self):
        User.objects.create_user("ana", "ana@example.com", PASSWORD)
        response = self.client.post(reverse("accounts:login"), {
            "username": "ana", "password": PASSWORD, "next": reverse("accounts:profile"),
        })
        self.assertRedirects(response, reverse("accounts:profile"))

    def test_csrf_is_required_for_signup_login_and_logout(self):
        client = Client(enforce_csrf_checks=True)
        for name in ["accounts:signup", "accounts:login", "accounts:logout"]:
            with self.subTest(name=name):
                self.assertEqual(client.post(reverse(name), {}).status_code, 403)
        client.get(reverse("accounts:signup"))
        token = client.cookies["csrftoken"].value
        response = client.post(reverse("accounts:signup"), {
            "username": "csrf-user", "first_name": "Teste", "email": "csrf@example.com",
            "password1": PASSWORD, "password2": PASSWORD, "csrfmiddlewaretoken": token,
        })
        self.assertEqual(response.status_code, 302)
        client.get(reverse("accounts:profile"))
        token = client.cookies["csrftoken"].value
        self.assertEqual(client.post(reverse("accounts:logout"), {"csrfmiddlewaretoken": token}).status_code, 302)

    def test_profile_validators_and_database_constraint(self):
        user = User.objects.create_user("ana", "ana@example.com", PASSWORD)
        profile = StudentProfile(user=user, preferred_study_minutes=0)
        with self.assertRaises(ValidationError):
            profile.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            profile.save()

    def test_profile_is_deleted_with_its_owner(self):
        self.registration()
        User.objects.get(username="ana").delete()
        self.assertFalse(StudentProfile.objects.exists())

    def test_admin_user_creation_requires_email_and_uses_account_validation(self):
        admin = User.objects.create_superuser("administrator", "admin@example.com", PASSWORD)
        self.client.force_login(admin)
        url = reverse("admin:accounts_user_add")
        data = {
            "username": "managed", "first_name": "Conta", "email": "",
            "password1": PASSWORD, "password2": PASSWORD,
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="managed").exists())
        data["email"] = "Managed@Example.com"
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(User.objects.get(username="managed").email, "managed@example.com")
