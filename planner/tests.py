from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from courses.models import Course,LectureNote
from .models import WeeklyAvailability,DateOverride,StudyPlan,PlanTask,DailyGoal
from .services import capacities,generate,preview
from progress.models import StudySession
class PlannerTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('plan-user'); self.course=Course.objects.create(user=self.user,name='DB'); self.lecture=LectureNote.objects.create(course=self.course,title='Lecture 1')
        self.client.force_login(self.user)
        for day in range(7): WeeklyAvailability.objects.create(user=self.user,weekday=day,capacity=1)
    def test_override_and_repeat(self):
        day=timezone.localdate(); item=DateOverride.objects.create(user=self.user,date=day,capacity=0); cap=capacities(self.user)
        self.assertEqual(cap(day),0); self.assertEqual(cap(day+timedelta(days=7)),1); item.delete(); self.assertEqual(capacities(self.user)(day),1)
    def test_generation_single_active(self):
        first,_=generate(self.user); second,_=generate(self.user); first.refresh_from_db(); self.assertFalse(first.active); self.assertTrue(second.active); self.assertEqual(StudyPlan.objects.filter(user=self.user,active=True).count(),1)
    def test_complete_once(self):
        plan,_=generate(self.user); task=plan.tasks.first(); url=reverse('planner:complete',args=[task.pk]); self.assertEqual(self.client.post(url).status_code,302); self.client.post(url)
        self.lecture.refresh_from_db(); self.assertEqual(self.lecture.progress,100); self.assertEqual(StudySession.objects.filter(user=self.user).count(),1)
    def test_private_task(self):
        plan,_=generate(self.user); task=plan.tasks.first(); other=get_user_model().objects.create_user('plan-other'); self.client.force_login(other)
        self.assertEqual(self.client.post(reverse('planner:complete',args=[task.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('planner:history',args=[plan.pk])).status_code,404)
    def test_history_survives_note_delete(self):
        plan,_=generate(self.user); self.lecture.delete(); task=plan.tasks.first(); self.assertIsNone(task.lecture_id); self.assertEqual(task.lecture_label,'Lecture 1')
    def test_planner_page(self):
        generate(self.user); self.assertContains(self.client.get(reverse('planner:index')),'Lecture 1')

    def test_complete_with_actual_minutes(self):
        plan,_=generate(self.user)
        self.client.post(reverse('planner:complete',args=[plan.tasks.first().pk]),{'actual_minutes':80})
        self.assertEqual(StudySession.objects.get(user=self.user).actual_minutes,80)

    def test_invalid_actual_minutes_does_not_complete(self):
        plan,_=generate(self.user)
        self.client.post(reverse('planner:complete',args=[plan.tasks.first().pk]),{'actual_minutes':-1})
        self.lecture.refresh_from_db()
        self.assertEqual(self.lecture.progress,0)
