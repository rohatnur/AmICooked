from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from planner.models import DailyGoal
from .models import StudySession

class ProgressDisplayTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('progress-review')
        self.client.force_login(self.user)
        self.today=timezone.localdate()
        self.url=reverse('progress:index')
    def record(self, day, units=100, minutes=None):
        return StudySession.objects.create(user=self.user,date=day,units=units,course_label='DB',lecture_label='Lecture',actual_minutes=minutes)
    def test_each_completed_goal_fills_bar(self):
        for offset,units in [(1,100),(0,200)]:
            day=self.today-timedelta(days=offset)
            DailyGoal.objects.create(user=self.user,date=day,units=units)
            for i in range(units//100): self.record(day)
        response=self.client.get(self.url)
        self.assertEqual([d['bar_pct'] for d in response.context['chart'][-2:]],[100,100])
        self.assertEqual([d['completion'] for d in response.context['chart'][-2:]],[100,100])
    def test_exceeded_goal_and_no_goal(self):
        DailyGoal.objects.create(user=self.user,date=self.today,units=50)
        self.record(self.today)
        chart=self.client.get(self.url).context['chart']
        self.assertEqual(chart[-1]['completion'],200)
        self.assertEqual(chart[-1]['bar_pct'],100)
        self.assertIsNone(chart[-2]['completion'])
    def test_history_default_and_date_filter(self):
        old=self.record(self.today-timedelta(days=10)); new=self.record(self.today)
        self.assertEqual(list(self.client.get(self.url).context['sessions']),[new])
        self.assertEqual(list(self.client.get(self.url,{'history':'all','end':old.date.isoformat()}).context['sessions']),[old])
        self.assertEqual(StudySession.objects.filter(user=self.user).count(),2)
    def test_history_pagination_and_ownership(self):
        for i in range(21): self.record(self.today)
        other=get_user_model().objects.create_user('progress-other')
        StudySession.objects.create(user=other,date=self.today,units=100,course_label='Private',lecture_label='Private')
        response=self.client.get(self.url,{'history':'all','page':2})
        self.assertEqual(len(response.context['sessions']),1)
        self.assertEqual(response.context['history_page'].paginator.count,21)
