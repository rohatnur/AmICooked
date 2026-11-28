from django.test import TestCase
from django.contrib.auth import get_user_model
from courses.models import Course,LectureNote
from .models import UserAchievement
from .services import refresh_badges
class BadgeTests(TestCase):
    def test_awarded_only_once(self):
        user=get_user_model().objects.create_user('badge-user'); course=Course.objects.create(user=user,name='DB'); LectureNote.objects.create(course=course,title='Lecture',progress=100)
        refresh_badges(user); refresh_badges(user); self.assertEqual(UserAchievement.objects.filter(user=user,achievement__key='first').count(),1)
