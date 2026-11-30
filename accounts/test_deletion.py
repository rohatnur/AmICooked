from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from accounts.deletion import _token
from achievements.models import Achievement, UserAchievement
from analysis.models import Analysis
from courses.models import Course, LectureNote
from exams.models import Exam
from humor.models import HumorMessage
from planner.models import WeeklyAvailability, DateOverride, StudyPlan, PlanTask, DailyGoal
from progress.models import StudySession


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', LANGUAGE_CODE='en')
class DeleteAccountTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user('deletable', 'delete@example.com', 'StudyTest!729')
        self.other = User.objects.create_user('other', 'other@example.com', 'StudyTest!729')
        self.client.force_login(self.user)
        self.request_url = reverse('accounts:delete_request')

    def request_link(self):
        response = self.client.post(self.request_url, {'password': 'StudyTest!729'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])
        return mail.outbox[0].body.splitlines()[-1].split('testserver', 1)[1]

    def test_wrong_password_sends_no_mail(self):
        self.assertEqual(self.client.post(self.request_url, {'password': 'wrong'}).status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
        self.assertTrue(get_user_model().objects.filter(pk=self.user.pk).exists())

    def test_mail_failure_does_not_delete(self):
        with patch('accounts.deletion.send_mail', side_effect=RuntimeError('failed')):
            self.assertEqual(self.client.post(self.request_url, {'password': 'StudyTest!729'}).status_code, 200)
        self.assertTrue(get_user_model().objects.filter(pk=self.user.pk).exists())

    def test_link_get_is_safe_and_wrong_account_cannot_confirm(self):
        url = self.request_link()
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertTrue(get_user_model().objects.filter(pk=self.user.pk).exists())
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url).status_code, 400)
        self.assertTrue(get_user_model().objects.filter(pk=self.user.pk).exists())

    def test_expired_and_changed_password_tokens_rejected(self):
        with patch('django.core.signing.time.time', return_value=1000):
            token = _token(self.user)
        with patch('django.core.signing.time.time', return_value=2801):
            self.assertEqual(self.client.post(reverse('accounts:delete_confirm', args=[token])).status_code, 400)
        token = _token(self.user)
        self.user.set_password('NewStudy!830')
        self.user.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(reverse('accounts:delete_confirm', args=[token])).status_code, 400)

    def test_confirmation_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(reverse('accounts:delete_confirm', args=[_token(self.user)])).status_code, 403)

    def test_delete_cascades_and_removes_all_own_sessions_only(self):
        today = timezone.localdate()
        course = Course.objects.create(user=self.user, name='Database')
        note = LectureNote.objects.create(course=course, title='Lecture 1')
        exam = Exam.objects.create(course=course, title='Final', exam_datetime=timezone.now()+timedelta(days=2))
        exam.notes.add(note)
        plan = StudyPlan.objects.create(user=self.user, priority=course)
        task = PlanTask.objects.create(plan=plan, lecture=note, date=today, target_progress=100, units=100)
        profile, _ = Profile.objects.get_or_create(user=self.user)
        objects = [course, note, exam, plan, task, profile,
                   WeeklyAvailability.objects.create(user=self.user, weekday=0),
                   DateOverride.objects.create(user=self.user, date=today, capacity=1),
                   DailyGoal.objects.create(user=self.user, date=today, units=100),
                   StudySession.objects.create(user=self.user, lecture=note, course_label='Database', lecture_label='Lecture 1', date=today, units=50),
                   Analysis.objects.create(user=self.user, exam=exam, exam_label='Final', exam_datetime=exam.exam_datetime, score=50),
                   HumorMessage.objects.create(user=self.user, context_key='test', language='en', text='test')]
        badge, _ = Achievement.objects.get_or_create(key='delete-test', defaults={'name':'Test'})
        objects.append(UserAchievement.objects.create(user=self.user, achievement=badge))
        other_course = Course.objects.create(user=self.other, name='Keep')
        other_client = Client(); other_client.force_login(self.other)
        other_session = other_client.session.session_key
        second_client = Client(); second_client.force_login(self.user)
        own_session = second_client.session.session_key
        url = self.request_link()
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertFalse(get_user_model().objects.filter(pk=self.user.pk).exists())
        for obj in objects:
            self.assertFalse(type(obj).objects.filter(pk=obj.pk).exists(), type(obj).__name__)
        self.assertFalse(Exam.notes.through.objects.filter(exam_id=exam.pk).exists())
        self.assertFalse(Session.objects.filter(pk=own_session).exists())
        self.assertTrue(Session.objects.filter(pk=other_session).exists())
        self.assertTrue(Course.objects.filter(pk=other_course.pk).exists())
        self.assertTrue(Achievement.objects.filter(pk=badge.pk).exists())
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.post(url).status_code, 302)  # logged out; no replay
        get_user_model().objects.create_user('new', self.user.email, 'StudyTest!729')
