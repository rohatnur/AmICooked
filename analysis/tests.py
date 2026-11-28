from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from courses.models import Course,LectureNote
from exams.models import Exam
from planner.models import WeeklyAvailability
from .services import evaluate
from .models import Analysis
class RiskTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('risk-user'); self.course=Course.objects.create(user=self.user,name='Math'); self.exam=Exam.objects.create(course=self.course,title='Final',exam_datetime=timezone.now()+timedelta(days=3)); self.client.force_login(self.user)
    def test_no_notes_no_score(self): self.assertIsNone(evaluate(self.exam)['score'])
    def test_complete_zero_risk(self):
        LectureNote.objects.create(course=self.course,title='Done',progress=100); self.assertEqual(evaluate(self.exam)['score'],0)
    def test_more_capacity_less_risk(self):
        for i in range(5): LectureNote.objects.create(course=self.course,title=f'Lecture {i}')
        old=evaluate(self.exam)['score'];
        for d in range(7): WeeklyAvailability.objects.create(user=self.user,weekday=d,capacity=3)
        self.assertLess(evaluate(self.exam)['score'],old)
    def test_save_and_history(self):
        LectureNote.objects.create(course=self.course,title='A'); self.assertEqual(self.client.post(reverse('analysis:save',args=[self.exam.pk])).status_code,302); self.assertEqual(Analysis.objects.filter(user=self.user).count(),1); self.exam.delete(); self.assertEqual(Analysis.objects.filter(user=self.user,exam__isnull=True).count(),1)
