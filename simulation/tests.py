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

    def test_minute_change_requires_preview_and_applies_exactly(self):
        WeeklyAvailability.objects.filter(user=self.user).update(minutes=30)
        data={'extra':0,'extra_minutes':30,'action':'preview'}
        response=self.client.post(reverse('simulation:index'),data)
        self.assertEqual(response.status_code,200)
        self.assertFalse(DateOverride.objects.exists())
        self.assertEqual(response.context['alternative_days'][0]['minutes'],60)
        data.update(action='apply',preview_token=response.context['preview_token'])
        self.assertEqual(self.client.post(reverse('simulation:index'),data).status_code,302)
        self.assertEqual(DateOverride.objects.filter(user=self.user,minutes=60).count(),14)

    def test_cancel_links_and_preview_do_not_change_plan(self):
        url=reverse('simulation:index')+'?source=exams'
        response=self.client.get(url)
        self.assertEqual(response.context['cancel_url'],reverse('exams:index'))
        self.assertNotContains(response,'scenario-presets')
        response=self.client.post(url,{'extra':1,'action':'preview'})
        self.assertEqual(response.context['cancel_url'],reverse('exams:index'))
        self.assertContains(response,'href="'+reverse('exams:index')+'"',count=4)
        self.assertFalse(DateOverride.objects.exists())
        self.assertEqual(StudyPlan.objects.get(active=True).pk,self.plan.pk)

    def test_cancel_returns_only_to_owned_exam(self):
        from exams.models import Exam
        from django.utils import timezone
        from datetime import timedelta
        exam=Exam.objects.create(course=self.course,title='Final',exam_datetime=timezone.now()+timedelta(days=5))
        url=reverse('simulation:index')+'?source=exam&exam='+str(exam.pk)
        self.assertEqual(self.client.get(url).context['cancel_url'],reverse('analysis:detail',args=[exam.pk]))
        other=get_user_model().objects.create_user('cancel-other')
        self.client.force_login(other)
        self.assertEqual(self.client.get(url).context['cancel_url'],reverse('planner:index'))
