from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Semester, Subject
from apps.accounts.models import StudentProfile
from apps.calendar_app.models import Event
from apps.planner.models import AvailabilityWindow

User = get_user_model()
PASSWORD = "Test-password-1387!"


def routine_data(*windows, **changes):
    data = {
        "preferred_study_minutes": "50", "max_daily_study_minutes": "240", "weekly_goal_hours": "12",
        "peak_shift": "evening", "data_consent": "on",
        "form-TOTAL_FORMS": str(len(windows)), "form-INITIAL_FORMS": "0",
        "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000",
    }
    for index, (weekday, start, end) in enumerate(windows):
        data.update({f"form-{index}-weekday": str(weekday), f"form-{index}-start_time": start, f"form-{index}-end_time": end})
    data.update(changes)
    return data


class RoutineViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = User.objects.create_user("routine-a", "ra@example.invalid", PASSWORD)
        cls.b = User.objects.create_user("routine-b", "rb@example.invalid", PASSWORD)

    def setUp(self):
        self.client.force_login(self.a)

    def test_anonymous_users_are_sent_to_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("planner:routine")).status_code, 302)
        self.assertEqual(self.client.post(reverse("planner:routine"), routine_data()).status_code, 302)

    def test_routine_saves_profile_windows_and_consent(self):
        data = routine_data((0, "19:00", "21:00"), (2, "08:00", "10:00"))
        self.assertEqual(self.client.post(reverse("planner:routine"), data).status_code, 302)
        profile = StudentProfile.objects.get(user=self.a)
        self.assertEqual((profile.max_daily_study_minutes, profile.weekly_goal_hours, profile.peak_shift), (240, 12, "evening"))
        self.assertTrue(profile.onboarding_completed)
        self.assertTrue(profile.data_consent)
        self.assertIsNotNone(profile.data_consent_at)
        self.assertEqual(AvailabilityWindow.objects.filter(user=self.a).count(), 2)
        self.assertFalse(AvailabilityWindow.objects.filter(user=self.b).exists())

    def test_withdrawing_consent_clears_the_timestamp(self):
        self.client.post(reverse("planner:routine"), routine_data((0, "19:00", "21:00")))
        data = routine_data((0, "19:00", "21:00"))
        data.pop("data_consent")
        window = AvailabilityWindow.objects.get(user=self.a)
        data.update({"form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "1", "form-0-id": str(window.pk)})
        self.assertEqual(self.client.post(reverse("planner:routine"), data).status_code, 302)
        profile = StudentProfile.objects.get(user=self.a)
        self.assertFalse(profile.data_consent)
        self.assertIsNone(profile.data_consent_at)

    def test_overlapping_windows_are_rejected_without_saving_anything(self):
        response = self.client.post(reverse("planner:routine"), routine_data((0, "19:00", "21:00"), (0, "20:00", "22:00")))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(AvailabilityWindow.objects.filter(user=self.a).exists())
        self.assertFalse(StudentProfile.objects.filter(user=self.a, onboarding_completed=True).exists())

    def test_invalid_values_are_rejected(self):
        for changes in ({"weekly_goal_hours": "0"}, {"max_daily_study_minutes": "5"}, {"peak_shift": "madrugada"}):
            response = self.client.post(reverse("planner:routine"), routine_data((0, "19:00", "21:00"), **changes))
            self.assertEqual(response.status_code, 200, changes)
        response = self.client.post(reverse("planner:routine"), routine_data((0, "21:00", "19:00")))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(AvailabilityWindow.objects.filter(user=self.a).exists())

    def test_another_accounts_window_cannot_be_edited_through_a_forged_id(self):
        foreign = AvailabilityWindow.objects.create(user=self.b, weekday=1, start_time=time(8), end_time=time(9))
        data = routine_data((1, "10:00", "11:00"), **{"form-INITIAL_FORMS": "1", "form-0-id": str(foreign.pk)})
        response = self.client.post(reverse("planner:routine"), data)
        self.assertEqual(response.status_code, 200)
        foreign.refresh_from_db()
        self.assertEqual((foreign.user_id, foreign.start_time), (self.b.pk, time(8)))
        self.assertFalse(AvailabilityWindow.objects.filter(user=self.a).exists())


class PlannerDataModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("model-a", "ma@example.invalid", PASSWORD)
        cls.semester = Semester.objects.create(user=cls.user, name="P", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))
        cls.subject = Subject.objects.create(user=cls.user, semester=cls.semester, name="BD")

    def event(self, **extra):
        start = timezone.now()
        data = dict(user=self.user, title="Evento", start=start, end=start + timedelta(hours=1), category="study")
        data.update(extra)
        return Event(**data)

    def test_defaults(self):
        self.assertEqual(self.subject.difficulty, 3)
        event = self.event(); event.save()
        self.assertEqual((event.status, event.source, event.weight), ("planned", "manual", None))

    def test_weight_only_for_assessments_and_within_range(self):
        with self.assertRaises(ValidationError):
            self.event(weight=20).save()
        self.event(category="exam", subject=self.subject, weight=30).save()
        for weight in (0, 101):
            with self.assertRaises(ValidationError):
                self.event(category="exam", subject=self.subject, weight=weight).save()

    def test_status_only_for_study_sessions(self):
        self.event(status="done").save()
        with self.assertRaises(ValidationError):
            self.event(category="personal", status="missed").save()

    def test_database_constraints_back_up_the_model_rules(self):
        event = self.event(); event.save()
        for changes in ({"status": "done", "category": "personal"}, {"weight": 10}, {"source": "robot"}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Event.objects.filter(pk=event.pk).update(**changes)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Subject.objects.filter(pk=self.subject.pk).update(difficulty=9)

    def test_availability_window_rules(self):
        with self.assertRaises(ValidationError):
            AvailabilityWindow(user=self.user, weekday=0, start_time=time(10), end_time=time(9)).save()
        with self.assertRaises(ValidationError):
            AvailabilityWindow(user=self.user, weekday=0, start_time=time(10), end_time=time(10, 10)).save()
        window = AvailabilityWindow(user=self.user, weekday=0, start_time=time(10), end_time=time(11, 30))
        window.save()
        self.assertEqual(window.duration_minutes, 90)

    def test_old_form_posts_without_new_fields_still_work(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("academics:subject_create"), {"name": "Redes", "semester": self.semester.pk})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Subject.objects.get(name="Redes").difficulty, 3)
        data = {"title": "Estudo", "category": "study", "start": "2026-11-20T09:00", "end": "2026-11-20T10:00"}
        self.assertEqual(self.client.post(reverse("calendar_app:event_create"), data).status_code, 302)
        self.assertEqual(Event.objects.get(title="Estudo").status, "planned")

    def test_assessment_form_accepts_optional_weight(self):
        self.client.force_login(self.user)
        data = {"title": "P1", "category": "exam", "subject": self.subject.pk, "start": "2026-11-20T09:00", "end": "2026-11-20T10:00", "weight": "35"}
        self.assertEqual(self.client.post(reverse("academics:assessment_create"), data).status_code, 302)
        self.assertEqual(Event.objects.get(title="P1").weight, 35)
