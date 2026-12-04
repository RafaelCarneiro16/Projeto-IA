from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Semester, Subject
from apps.calendar_app.models import Event
from apps.study_plans.models import StudyPlan, StudyTask


class OrganizationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.a = User.objects.create_user("student-a", "a@example.invalid", "Test-password-1387!")
        cls.b = User.objects.create_user("student-b", "b@example.invalid", "Test-password-1387!")
        cls.semester_a = Semester.objects.create(user=cls.a, name="Período A", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))
        cls.semester_b = Semester.objects.create(user=cls.b, name="Período B", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31))
        cls.subject_a = Subject.objects.create(user=cls.a, semester=cls.semester_a, name="Disciplina A")
        cls.subject_b = Subject.objects.create(user=cls.b, semester=cls.semester_b, name="Disciplina B")
        cls.plan = StudyPlan.objects.create(user=cls.a, name="Plano A", objective="Aprender", start_date=date(2026, 1, 1), deadline=date(2026, 12, 31))

    def setUp(self):
        self.client.force_login(self.a)

    def test_all_public_pages_work_for_authenticated_users(self):
        for name in ("assistant:index", "calendar_app:index", "academics:index", "study_plans:index"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_semester_create_edit_delete_and_ownership(self):
        response = self.client.post(reverse("academics:semester_create"), {"name": "Novo", "start_date": "2027-01-01", "end_date": "2027-06-30", "user": self.b.pk})
        self.assertEqual(response.status_code, 302)
        obj = Semester.objects.get(name="Novo")
        self.assertEqual(obj.user_id, self.a.pk)
        self.assertEqual(self.client.post(reverse("academics:semester_edit", args=[obj.pk]), {"name": "Editado", "start_date": "2027-01-01", "end_date": "2027-06-30"}).status_code, 302)
        obj.refresh_from_db(); self.assertEqual(obj.name, "Editado")
        self.assertEqual(self.client.get(reverse("academics:semester_delete", args=[obj.pk])).status_code, 200)
        self.assertTrue(Semester.objects.filter(pk=obj.pk).exists())
        self.assertEqual(self.client.post(reverse("academics:semester_delete", args=[obj.pk])).status_code, 302)
        self.assertFalse(Semester.objects.filter(pk=obj.pk).exists())

    def test_other_users_records_are_404_for_read_edit_delete(self):
        for route in ("academics:semester_edit", "academics:semester_delete"):
            for method in (self.client.get, self.client.post):
                self.assertEqual(method(reverse(route, args=[self.semester_b.pk])).status_code, 404)
        for route in ("academics:subject_edit", "academics:subject_delete"):
            self.assertEqual(self.client.get(reverse(route, args=[self.subject_b.pk])).status_code, 404)

    def test_subject_cannot_reference_another_accounts_semester(self):
        response = self.client.post(reverse("academics:subject_create"), {"name": "Inválida", "semester": self.semester_b.pk})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Subject.objects.filter(name="Inválida").exists())
        with self.assertRaises(ValidationError):
            Subject.objects.create(user=self.a, semester=self.semester_b, name="Também inválida")

    def test_invalid_date_ranges_are_rejected(self):
        response = self.client.post(reverse("academics:semester_create"), {"name": "Inválido", "start_date": "2027-06-30", "end_date": "2027-01-01"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Semester.objects.filter(name="Inválido").exists())
        with self.assertRaises(ValidationError):
            Event.objects.create(user=self.a, title="Inválido", start=timezone.now(), end=timezone.now()-timedelta(hours=1))

    def test_subject_schedule_creates_and_updates_calendar_blocks(self):
        semester = Semester.objects.create(
            user=self.a, name="Período curto", start_date=date(2026, 11, 30), end_date=date(2026, 12, 6),
        )
        data = {"name": "Inteligência Artificial", "semester": semester.pk,
                "class_times_0": "08:00–09:40", "class_times_2": "14:00-15:00, 16:00-17:00"}
        self.assertEqual(self.client.post(reverse("academics:subject_create"), data).status_code, 302)
        subject = Subject.objects.get(name=data["name"])
        response = self.client.get(reverse("calendar_app:events"), {
            "start": "2026-11-29T00:00:00-03:00", "end": "2026-12-14T00:00:00-03:00", "scope": "all",
        })
        self.assertEqual([event["title"] for event in response.json()], [subject.name] * 3)
        self.assertEqual(list(subject.generated_classes.values_list("category", flat=True)), ["class"] * 3)

        data["class_times_2"] = ""
        url = reverse("academics:subject_edit", args=[subject.pk])
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(subject.generated_classes.count(), 1)
        self.assertEqual(self.client.post(reverse("academics:semester_edit", args=[semester.pk]), {
            "name": semester.name, "start_date": "2026-11-30", "end_date": "2026-12-07",
        }).status_code, 302)
        self.assertEqual(subject.generated_classes.count(), 2)
        self.assertEqual(self.client.post(reverse("academics:subject_delete", args=[subject.pk])).status_code, 302)
        self.assertFalse(Event.objects.filter(title=data["name"]).exists())

    def test_subject_schedule_rejects_overlapping_intervals(self):
        response = self.client.post(reverse("academics:subject_create"), {
            "name": "Horário inválido", "semester": self.semester_a.pk,
            "class_times_0": "08:00-10:00, 09:00-11:00",
        })
        self.assertFormError(response.context["form"], "class_times_0", "Os horários de aula deste dia não podem se sobrepor.")
        self.assertFalse(Event.objects.exists())

    def event_data(self, **extra):
        data = {"title": "Prova A", "category": "exam", "subject": self.subject_a.pk, "start": "2026-11-20T09:00", "end": "2026-11-20T10:00", "description": "Revisar"}
        data.update(extra); return data

    def test_assessment_appears_in_academics_and_calendar_feed(self):
        self.assertEqual(self.client.post(reverse("academics:assessment_create"), self.event_data()).status_code, 302)
        self.assertContains(self.client.get(reverse("academics:index")), "Prova A")
        response = self.client.get(reverse("calendar_app:events"), {"start": "2026-11-01T00:00:00-03:00", "end": "2026-12-01T00:00:00-03:00"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["title"], "Prova A")

    def test_event_cannot_attach_another_accounts_subject(self):
        self.assertEqual(self.client.post(reverse("calendar_app:event_create"), self.event_data(subject=self.subject_b.pk)).status_code, 200)
        self.assertFalse(Event.objects.exists())

    def test_calendar_feed_only_returns_own_events(self):
        start = timezone.now()
        own = Event.objects.create(user=self.a, title="Meu evento", start=start, end=start+timedelta(hours=1))
        other = Event.objects.create(user=self.b, title="Evento privado", start=start, end=start+timedelta(hours=1))
        response = self.client.get(reverse("calendar_app:events"), {"start": (start-timedelta(days=1)).isoformat(), "end": (start+timedelta(days=1)).isoformat()})
        self.assertEqual([item["id"] for item in response.json()], [str(own.pk)])
        self.assertNotContains(response, other.title)
        self.assertEqual(self.client.get(reverse("calendar_app:event_edit", args=[other.pk])).status_code, 404)

    def test_calendar_rejects_invalid_or_unbounded_ranges(self):
        for params in ({}, {"start": "bad", "end": "bad"}, {"start": "2020-01-01", "end": "2030-01-01"}):
            self.assertEqual(self.client.get(reverse("calendar_app:events"), params).status_code, 400)

    def test_deleting_subject_preserves_events(self):
        now = timezone.now()
        event = Event.objects.create(user=self.a, subject=self.subject_a, title="Evento", start=now, end=now+timedelta(hours=1))
        self.client.post(reverse("academics:subject_delete", args=[self.subject_a.pk]))
        event.refresh_from_db(); self.assertIsNone(event.subject_id)

    def test_plan_progress_follows_real_completed_tasks(self):
        first = StudyTask.objects.create(user=self.a, plan=self.plan, title="Primeira", due_date=date(2026, 11, 20))
        StudyTask.objects.create(user=self.a, plan=self.plan, title="Segunda")
        self.assertEqual(self.plan.progress, 0)
        self.assertEqual(self.client.get(reverse("study_plans:task_toggle", args=[first.pk])).status_code, 405)
        self.assertEqual(self.client.post(reverse("study_plans:task_toggle", args=[first.pk])).status_code, 302)
        self.assertEqual(self.plan.progress, 50)

    def test_task_deadlines_and_owner_are_validated(self):
        with self.assertRaises(ValidationError):
            StudyTask.objects.create(user=self.a, plan=self.plan, title="Fora", due_date=date(2027, 1, 1))
        with self.assertRaises(ValidationError):
            StudyTask.objects.create(user=self.b, plan=self.plan, title="Outro usuário")

    def test_plan_and_tasks_crud(self):
        response = self.client.post(reverse("study_plans:plan_create"), {"name": "Novo plano", "objective": "Objetivo", "goal_type": "enem", "status": "active", "start_date": "2026-01-01", "deadline": "2026-12-31"})
        self.assertEqual(response.status_code, 302)
        plan = StudyPlan.objects.get(name="Novo plano")
        self.assertEqual(self.client.post(reverse("study_plans:task_create"), {"plan": plan.pk, "title": "Revisar", "due_date": "2026-12-01"}).status_code, 302)
        task = plan.tasks.get()
        self.assertEqual(self.client.post(reverse("study_plans:task_edit", args=[task.pk]), {"plan": plan.pk, "title": "Revisão", "completed": "on"}).status_code, 302)
        self.assertEqual(self.client.post(reverse("study_plans:plan_delete", args=[plan.pk])).status_code, 302)
        self.assertFalse(StudyTask.objects.filter(pk=task.pk).exists())

    def test_csrf_and_anonymous_protection_on_crud(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse("academics:semester_create"), {}).status_code, 403)
        self.assertEqual(Client().post(reverse("academics:semester_create"), {}).status_code, 302)

    def test_personal_preferences_and_profile_edits_are_scoped(self):
        response = self.client.post(reverse("accounts:profile"), {"first_name": "Nome novo", "last_name": "Silva", "email": "updated@example.invalid", "user": self.b.pk})
        self.assertEqual(response.status_code, 302)
        self.a.refresh_from_db(); self.b.refresh_from_db()
        self.assertEqual(self.a.email, "updated@example.invalid")
        self.assertEqual(self.b.email, "b@example.invalid")
        response = self.client.post(reverse("accounts:settings"), {"education_level": "higher", "study_goal": "Estudar", "preferred_study_minutes": 30, "theme": "dark"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.a.student_profile.theme, "dark")

    def test_password_change_preserves_session(self):
        response = self.client.post(reverse("accounts:password_change"), {"old_password": "Test-password-1387!", "new_password1": "New-test-password-8713!", "new_password2": "New-test-password-8713!"})
        self.assertEqual(response.status_code, 302)
        self.a.refresh_from_db(); self.assertTrue(self.a.check_password("New-test-password-8713!"))
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)

    def test_other_accounts_plans_and_tasks_cannot_be_mutated(self):
        plan = StudyPlan.objects.create(user=self.b, name="Plano privado", objective="Privado", start_date=date(2026, 1, 1), deadline=date(2026, 12, 31))
        task = StudyTask.objects.create(user=self.b, plan=plan, title="Atividade privada")
        for name, obj in (("study_plans:plan_edit", plan), ("study_plans:plan_delete", plan), ("study_plans:task_edit", task), ("study_plans:task_delete", task), ("study_plans:task_toggle", task)):
            self.assertEqual(self.client.post(reverse(name, args=[obj.pk]), {}).status_code, 404)
        response = self.client.post(reverse("study_plans:task_create"), {"plan": plan.pk, "title": "Tentativa"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(StudyTask.objects.filter(title="Tentativa").exists())

    def test_invalid_preferences_and_foreign_email_are_rejected(self):
        response = self.client.post(reverse("accounts:profile"), {"first_name": "A", "last_name": "", "email": self.b.email})
        self.assertEqual(response.status_code, 200)
        self.a.refresh_from_db(); self.assertEqual(self.a.email, "a@example.invalid")
        response = self.client.post(reverse("accounts:settings"), {"education_level": "higher", "study_goal": "", "preferred_study_minutes": 0, "theme": "injected"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
