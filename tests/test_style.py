from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.planner.models import StudyStyleAnswer
from apps.planner.style import QUESTIONS

User = get_user_model()
PASSWORD = "Test-password-1387!"


def style_data(**overrides):
    data = {}
    for question in QUESTIONS:
        key = question["id"]
        first_option = question["opcoes"][0]["codigo"]
        data[key] = [first_option] if question["tipo"] == "multipla" else first_option
    data.update(overrides)
    return data


class StudyStyleViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = User.objects.create_user("style-a", "sa@example.invalid", PASSWORD)
        cls.b = User.objects.create_user("style-b", "sb@example.invalid", PASSWORD)

    def setUp(self):
        self.client.force_login(self.a)
        self.url = reverse("planner:style")

    def test_anonymous_users_are_sent_to_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.assertEqual(self.client.post(self.url, style_data()).status_code, 302)

    def test_page_shows_questions_and_multiple_choice_limit(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        for question in QUESTIONS:
            self.assertContains(response, question["texto"])
        self.assertContains(response, "Selecione até 3 opções.")

    def test_complete_submission_saves_stable_codes_and_multiple_choices(self):
        response = self.client.post(
            self.url,
            style_data(Q01=["rel", "gri"], Q02="nunca"),
        )
        self.assertRedirects(response, self.url)
        self.assertEqual(StudyStyleAnswer.objects.filter(user=self.a).count(), 12)
        self.assertEqual(StudyStyleAnswer.objects.get(user=self.a, question_key="Q01").value, ["rel", "gri"])
        self.assertEqual(StudyStyleAnswer.objects.get(user=self.a, question_key="Q02").value, "nunca")
        self.assertContains(self.client.get(self.url), "aguardam validação acadêmica")

    def test_resubmitting_updates_answers_instead_of_duplicating(self):
        self.client.post(self.url, style_data(Q02="nunca"))
        self.client.post(self.url, style_data(Q02="quase_sempre"))
        self.assertEqual(StudyStyleAnswer.objects.filter(user=self.a).count(), 12)
        self.assertEqual(StudyStyleAnswer.objects.get(user=self.a, question_key="Q02").value, "quase_sempre")

    def test_incomplete_or_invalid_submissions_save_nothing(self):
        incomplete = style_data()
        incomplete.pop("Q01")
        self.assertEqual(self.client.post(self.url, incomplete).status_code, 200)
        self.assertEqual(self.client.post(self.url, style_data(Q02="unknown")).status_code, 200)
        self.assertEqual(self.client.post(self.url, style_data(Q01=["rel", "gri", "res", "exe"])).status_code, 200)
        self.assertFalse(StudyStyleAnswer.objects.filter(user=self.a).exists())

    def test_answers_are_private_to_each_account(self):
        self.client.post(self.url, style_data())
        self.assertFalse(StudyStyleAnswer.objects.filter(user=self.b).exists())
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(self.url), "Como isso entra no seu plano")

    def test_routine_save_returns_to_agenda_with_or_without_completed_questionnaire(self):
        routine = {
            "preferred_study_minutes": "50", "max_daily_study_minutes": "240", "weekly_goal_hours": "2", "peak_shift": "evening",
            "form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "0", "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000",
            "form-0-weekday": "0", "form-0-start_time": "19:00", "form-0-end_time": "21:00",
        }
        destination=reverse('calendar_app:index')+'?view=routine'
        self.assertRedirects(self.client.post(reverse("planner:routine"), routine), destination)
        self.client.post(self.url, style_data())
        routine.update({"form-INITIAL_FORMS": "1", "form-0-id": str(self.a.availabilitywindow_set.get().pk)})
        self.assertRedirects(self.client.post(reverse("planner:routine"), routine), destination)


class StudyStyleModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("style-model", "sm@example.invalid", PASSWORD)

    def test_unknown_question_and_invalid_codes_are_rejected(self):
        with self.assertRaises(ValidationError):
            StudyStyleAnswer(user=self.user, question_key="inexistente", value="never").save()
        with self.assertRaises(ValidationError):
            StudyStyleAnswer(user=self.user, question_key="Q02", value="not-an-option").save()
        with self.assertRaises(ValidationError):
            StudyStyleAnswer(user=self.user, question_key="Q01", value=["rel", "gri", "res", "exe"]).save()

    def test_one_answer_per_user_and_question_is_enforced(self):
        StudyStyleAnswer.objects.create(user=self.user, question_key="Q02", value="nunca")
        with self.assertRaises((ValidationError, IntegrityError)):
            StudyStyleAnswer.objects.create(user=self.user, question_key="Q02", value="raramente")

    def test_previous_scale_answers_can_be_retained_as_legacy_data(self):
        answer = StudyStyleAnswer.objects.create(user=self.user, question_key="legacy_org_1", value=3)
        self.assertEqual(answer.value, 3)

    def test_database_constraint_backs_up_unique_question_answers(self):
        StudyStyleAnswer.objects.create(user=self.user, question_key="Q02", value="nunca")
        with self.assertRaises((ValidationError, IntegrityError)), transaction.atomic():
            StudyStyleAnswer.objects.create(user=self.user, question_key="Q02", value="raramente")
