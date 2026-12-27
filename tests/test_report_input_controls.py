"""Supplementary regression checks for input handling in the isolated test database."""
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from courses.models import Course


class ReportInputControlTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("report-owner")
        other = get_user_model().objects.create_user("report-other")
        self.other_course = Course.objects.create(user=other, name="Other course")
        self.client.force_login(self.user)

    def test_plain_label_rejects_markup_and_description_is_escaped(self):
        label = "<b>Demo</b>"
        response = self.client.post(reverse("courses:course_create"),
                                    {"name": label, "description": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertFalse(Course.objects.filter(user=self.user).exists())

        response = self.client.post(reverse("courses:course_create"),
                                    {"name": "Demo", "description": label})
        self.assertEqual(response.status_code, 302)
        course = Course.objects.get(user=self.user)
        self.assertEqual(course.description, label)
        detail = self.client.get(reverse("courses:course_detail", args=[course.pk]))
        self.assertContains(detail, "&lt;b&gt;Demo&lt;/b&gt;")
        self.assertNotContains(detail, label)

    def test_orm_binds_quoted_text_as_data(self):
        name = "O'Reilly data"
        recorded = []

        def record_bound_value(execute, sql, params, many, context):
            if params and name in params:
                recorded.append((sql, params))
            return execute(sql, params, many, context)

        with connection.execute_wrapper(record_bound_value):
            response = self.client.post(reverse("courses:course_create"),
                                        {"name": name, "description": "Ordinary text"})
            self.assertEqual(response.status_code, 302)
            self.assertEqual(Course.objects.get(user=self.user, name=name).name, name)
        operations = [sql.lstrip().split()[0].upper() for sql, _ in recorded]
        self.assertIn("INSERT", operations)
        self.assertIn("SELECT", operations)
        self.assertTrue(all(name not in sql for sql, _ in recorded))
        self.assertEqual(Course.objects.filter(user=self.user).count(), 1)
        self.other_course.refresh_from_db()
        self.assertEqual(self.other_course.name, "Other course")
