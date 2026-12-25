"""Demonstrations use an isolated test database, never live Neon records."""
from unittest.mock import patch
import os
from pathlib import Path
from django.contrib.auth.models import User
from django.contrib.auth.hashers import identify_hasher
from django.db import DatabaseError, IntegrityError, transaction
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from courses.models import Course, LectureNote
from planner.models import WeeklyAvailability, DateOverride, StudyPlan
from accounts.templatetags.privacy import masked_email


class TrustworthyEngineeringTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("demo-student", "demo.student@example.com", "TestOnly!812")
        cls.other = User.objects.create_user("other-student", "other@example.com", "TestOnly!912")
        cls.course = Course.objects.create(user=cls.user, name="Data structures")
        cls.other_course = Course.objects.create(user=cls.other, name="Private course")
        cls.note = LectureNote.objects.create(course=cls.course, title="Lecture 1")
        for day in range(7):
            WeeklyAvailability.objects.create(user=cls.user, weekday=day, capacity=1, minutes=60)

    def setUp(self):
        self.client.force_login(self.user)

    def test_weekly_capacity_rolls_back_after_failure(self):
        """A real view saves rows; the scheduler then raises a controlled DB error."""
        post = {f"day{i}": 3 for i in range(7)}
        post.update({f"minutes{i}": 90 for i in range(7)})
        before = list(WeeklyAvailability.objects.filter(user=self.user).order_by("weekday").values_list("capacity", "minutes"))
        def fail_after_writes(*args, **kwargs):
            # Prove the transaction contains new values before the failure.
            assert WeeklyAvailability.objects.filter(user=self.user, capacity=3).count() == 7
            raise DatabaseError("private-internal-detail")
        with self.assertLogs("amicooked.safety", level="ERROR") as captured:
            with patch("planner.views.generate", side_effect=fail_after_writes):
                response = self.client.post(reverse("planner:availability"), post)
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, "temporarily unavailable", status_code=503)
        self.assertNotContains(response, "private-internal-detail", status_code=503)
        self.assertEqual(list(WeeklyAvailability.objects.filter(user=self.user).order_by("weekday").values_list("capacity", "minutes")), before)
        self.assertIn("DatabaseError", captured.output[0])
        self.assertNotIn("private-internal-detail", captured.output[0])
        self.assertNotIn(self.user.email, captured.output[0])
        print("\nSAFETY DEMO: seven tentative updates -> controlled DB failure -> all seven rolled back; HTTP 503 graceful page; safe ERROR log")
        print(captured.output[0])
        if os.getenv("AMICOOKED_SAVE_DEMO") == "1":
            output = Path("demo-output/safety-failure.html")
            output.parent.mkdir(exist_ok=True)
            output.write_bytes(response.content)
            print(f"Actual captured HTTP response: {output}")

    def test_course_delete_and_derived_updates_rollback_together(self):
        with self.assertLogs("amicooked.safety", level="ERROR"):
            with patch("courses.views.refresh_plan", side_effect=DatabaseError("test")):
                response = self.client.post(reverse("courses:course_delete", args=[self.course.pk]))
        self.assertEqual(response.status_code, 503)
        self.assertTrue(Course.objects.filter(pk=self.course.pk).exists())
        self.assertTrue(LectureNote.objects.filter(pk=self.note.pk).exists())

    def test_plain_label_validation_and_orm_storage(self):
        url = reverse("courses:course_create")
        result = self.client.post(url, {"name": "<b>Not a plain label</b>", "description": ""})
        self.assertContains(result, "plain-text name")
        self.assertFalse(Course.objects.filter(user=self.user, name="<b>Not a plain label</b>").exists())
        response = self.client.post(url, {"name": "O'Reilly data", "description": "Notes written as text"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Course.objects.filter(user=self.user, name="O'Reilly data").exists())

    def test_invalid_progress_is_rejected_and_db_constraint_protects_direct_updates(self):
        response = self.client.post(reverse("courses:lecture_progress", args=[self.note.pk]), {"amount": 101})
        self.assertEqual(response.status_code, 302)
        self.note.refresh_from_db()
        self.assertEqual(self.note.progress, 0)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LectureNote.objects.filter(pk=self.note.pk).update(progress=101)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LectureNote.objects.filter(pk=self.note.pk).update(completed_pages=1)
        self.note.refresh_from_db()
        self.assertEqual(self.note.progress, 0)

    def test_invalid_capacity_rejected_by_database_and_duplicate_disallowed(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            WeeklyAvailability.objects.filter(user=self.user, weekday=0).update(capacity=31)
        with self.assertRaises(IntegrityError), transaction.atomic():
            WeeklyAvailability.objects.create(user=self.user, weekday=0, capacity=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            DateOverride.objects.create(user=self.user, date=timezone.localdate(), capacity=1, minutes=1441)
        self.assertEqual(WeeklyAvailability.objects.get(user=self.user, weekday=0).capacity, 1)

    def test_privacy_masking_password_hash_and_ownership(self):
        response = self.client.get(reverse("courses:course_list"))
        self.assertContains(response, masked_email(self.user.email))
        self.assertNotContains(response, self.user.email)
        self.assertNotContains(response, self.other_course.name)
        self.assertEqual(self.client.get(reverse("courses:course_detail", args=[self.other_course.pk])).status_code, 404)
        self.assertNotEqual(self.user.password, "TestOnly!812")
        self.assertTrue(self.user.check_password("TestOnly!812"))
        self.assertIsNotNone(identify_hasher(self.user.password))

    def test_privacy_page_is_public_and_explains_limits(self):
        response = Client().get(reverse("accounts:privacy"))
        self.assertContains(response, "does not predict actual grades")
        self.assertContains(response, "password hash")

    def test_session_language_database_failure_is_graceful(self):
        with self.assertLogs("amicooked.safety", level="ERROR"):
            with patch("accounts.language.Profile.objects.filter", side_effect=DatabaseError("internal detail")):
                response = self.client.get(reverse("courses:course_list"))
        self.assertEqual(response.status_code, 503)
        self.assertNotContains(response, "internal detail", status_code=503)

    def test_csrf_missing_token_shows_safe_forbidden_page(self):
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.user)
        response = browser.post(reverse("courses:course_create"), {"name": "Not saved"})
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "not allowed", status_code=403)
        self.assertFalse(Course.objects.filter(user=self.user, name="Not saved").exists())
