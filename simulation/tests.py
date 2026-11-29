from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from courses.models import Course,LectureNote
from planner.models import WeeklyAvailability,DateOverride,StudyPlan
from planner.services import generate
class ScenarioTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('scenario-user'); self.course=Course.objects.create(user=self.user,name='DB'); LectureNote.objects.create(course=self.course,title='Lecture 1'); self.client.force_login(self.user)
        for d in range(7): WeeklyAvailability.objects.create(user=self.user,weekday=d,capacity=1)
        self.plan,_=generate(self.user)
    def test_preview_no_mutation(self):
        r=self.client.post(reverse('simulation:index'),{'extra':1,'action':'preview'}); self.assertEqual(r.status_code,200); self.assertEqual(DateOverride.objects.count(),0); self.assertEqual(StudyPlan.objects.count(),1)
        token=r.context['preview_token']; r=self.client.post(reverse('simulation:index'),{'extra':1,'action':'apply','preview_token':token}); self.assertEqual(r.status_code,302); self.assertEqual(DateOverride.objects.count(),14)
    def test_apply_requires_preview(self):
        r=self.client.post(reverse('simulation:index'),{'extra':1,'action':'apply'}); self.assertEqual(r.status_code,200); self.assertEqual(DateOverride.objects.count(),0)
    def test_historical_read_only(self):
        r=self.client.post(reverse('simulation:historical',args=[self.plan.pk]),{'extra':2}); self.assertEqual(r.status_code,200); self.assertEqual(StudyPlan.objects.count(),1)

    def test_preview_shows_daily_plan(self):
        response=self.client.post(reverse('simulation:index'),{'extra':-1,'action':'preview'})
        self.assertEqual(len(response.context['alternative_days']),14)
        self.assertTrue(all(not day['tasks'] for day in response.context['alternative_days']))
        self.assertEqual(StudyPlan.objects.count(),1)
