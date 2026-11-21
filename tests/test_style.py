from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import StudentProfile
from apps.planner.models import StudyStyleAnswer
from apps.planner.style import QUESTIONS

User = get_user_model()
PASSWORD = "Test-password-1387!"


def style_data(value=3, **overrides):
    data = {question.key: str(value) for question in QUESTIONS}
    data.update({key: str(val) for key, val in overrides.items()})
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

    def test_page_shows_every_question(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        for question in QUESTIONS:
            self.assertContains(response, question.text)

    def test_complete_submission_saves_ten_answers_and_derives_procrastination(self):
        response = self.client.post(self.url, style_data(adi_1=5, adi_2=1))
        self.assertRedirects(response, self.url)
        self.assertEqual(StudyStyleAnswer.objects.filter(user=self.a).count(), 10)
        self.assertEqual(StudentProfile.objects.get(user=self.a).procrastination_level, 5)
        page = self.client.get(self.url)
        self.assertContains(page, "Seu ritmo de estudo")
        self.assertContains(page, "antecipar seus blocos")

    def test_resubmitting_updates_instead_of_duplicating(self):
        self.client.post(self.url, style_data(adi_1=5, adi_2=1))
        self.client.post(self.url, style_data(adi_1=1, adi_2=5))
        self.assertEqual(StudyStyleAnswer.objects.filter(user=self.a).count(), 10)
        self.assertEqual(StudyStyleAnswer.objects.get(user=self.a, question_key="adi_1").value, 1)
        self.assertEqual(StudentProfile.objects.get(user=self.a).procrastination_level, 1)

    def test_incomplete_or_invalid_submissions_save_nothing(self):
        incomplete = style_data(); incomplete.pop("org_1")
        self.assertEqual(self.client.post(self.url, incomplete).status_code, 200)
        self.assertEqual(self.client.post(self.url, style_data(org_1=9)).status_code, 200)
        self.assertEqual(self.client.post(self.url, style_data(org_1="abc")).status_code, 200)
        self.assertFalse(StudyStyleAnswer.objects.filter(user=self.a).exists())

    def test_answers_are_private_to_each_account(self):
        self.client.post(self.url, style_data(org_1=5))
        self.assertFalse(StudyStyleAnswer.objects.filter(user=self.b).exists())
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(self.url), "Seu ritmo de estudo")

    def test_first_routine_save_continues_to_the_questionnaire_only_once(self):
        routine = {
            "preferred_study_minutes": "50", "max_daily_study_minutes": "240", "weekly_goal_hours": "2", "peak_shift": "evening",
            "form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "0", "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000",
            "form-0-weekday": "0", "form-0-start_time": "19:00", "form-0-end_time": "21:00",
        }
        self.assertRedirects(self.client.post(reverse("planner:routine"), routine), self.url)
        self.client.post(self.url, style_data())
        routine.update({"form-INITIAL_FORMS": "1", "form-0-id": str(self.a.availabilitywindow_set.get().pk)})
        self.assertRedirects(self.client.post(reverse("planner:routine"), routine), reverse("planner:routine"))


class StudyStyleModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("style-model", "sm@example.invalid", PASSWORD)

    def test_unknown_question_and_out_of_range_values_are_rejected(self):
        with self.assertRaises(ValidationError):
            StudyStyleAnswer(user=self.user, question_key="inexistente", value=3).save()
        with self.assertRaises(ValidationError):
            StudyStyleAnswer(user=self.user, question_key="org_1", value=6).save()

    def test_one_answer_per_user_and_question_in_the_database(self):
        StudyStyleAnswer.objects.create(user=self.user, question_key="org_1", value=3)
        with self.assertRaises((ValidationError, IntegrityError)):
            StudyStyleAnswer.objects.create(user=self.user, question_key="org_1", value=4)

    def test_database_constraint_backs_up_the_value_range(self):
        answer = StudyStyleAnswer.objects.create(user=self.user, question_key="org_1", value=3)
        with self.assertRaises(IntegrityError), transaction.atomic():
            StudyStyleAnswer.objects.filter(pk=answer.pk).update(value=9)
