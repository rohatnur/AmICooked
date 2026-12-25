"""Regression guard for network-bound pages; uses only the isolated test DB."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from courses.models import Course, LectureNote
from exams.models import Exam
from planner.models import WeeklyAvailability
from planner.services import generate, preview
from analysis.services import evaluate, upcoming_results, recovery


class QueryEfficiencyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user=get_user_model().objects.create_user(username="performance-demo")
        cls.exams=[]
        for i,days in enumerate((4,6,8,16)):
            c=Course.objects.create(user=cls.user,name=f"Course {i}")
            LectureNote.objects.bulk_create([
                LectureNote(course=c,title=f"Lecture {j+1}",estimated_minutes=60)
                for j in range(8)
            ])
            cls.exams.append(Exam.objects.create(course=c,title="Final",exam_datetime=timezone.now()+timedelta(days=days)))
        WeeklyAvailability.objects.bulk_create([
            WeeklyAvailability(user=cls.user,weekday=i,capacity=2,minutes=120) for i in range(7)
        ])

    def setUp(self):
        self.client.force_login(self.user)
        generate(self.user,priority=self.exams[-1].course_id)

    def test_bounded_read_queries(self):
        for url,bound in (("/planner/",45),("/analysis/",25),("/exams/",25)):
            with self.subTest(url=url), CaptureQueriesContext(connection) as queries:
                response=self.client.get(url)
            self.assertEqual(response.status_code,200)
            self.assertLessEqual(len(queries),bound)

    def test_plan_update_query_budget_and_same_assignment(self):
        before,_=preview(self.user)
        with CaptureQueriesContext(connection) as queries:
            response=self.client.post("/planner/generate/",{"priority":self.exams[-1].course_id},follow=True)
        self.assertEqual(response.status_code,200)
        self.assertLessEqual(len(queries),100)
        after,_=preview(self.user)
        self.assertEqual(before,after)

    def test_batch_risk_and_recovery_share_only_current_operation(self):
        tasks,_=preview(self.user)
        rows=upcoming_results(self.user,tasks)
        self.assertEqual([r for _,r in rows],[evaluate(e,tasks) for e,_ in rows])
        # A gap invokes the bounded scenario search. All candidates share
        # the initial request's inputs rather than querying them repeatedly.
        gap=next(e for e,r in rows if r["unplanned"])
        with CaptureQueriesContext(connection) as queries:
            recovery(self.user,gap,rows)
        self.assertLessEqual(len(queries),20)
        WeeklyAvailability.objects.filter(user=self.user).update(capacity=1,minutes=60)
        next_rows=upcoming_results(self.user,tasks)
        self.assertEqual([r for _,r in next_rows],[evaluate(e,tasks) for e,_ in next_rows])
