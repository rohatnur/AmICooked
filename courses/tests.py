from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.exceptions import ValidationError

from .models import Course, LectureNote


class CoursesTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='student1',
            password='StudyTest!729'
        )

        self.other_user = User.objects.create_user(
            username='student2',
            password='StudyTest!829'
        )

        self.course = Course.objects.create(
            user=self.user,
            name='Database'
        )

        self.other_course = Course.objects.create(
            user=self.other_user,
            name='Anatomy'
        )

        self.lecture = LectureNote.objects.create(
            course=self.course,
            title='Lecture 1',
            page_count=50,
            completed_pages=20
        )

        self.client.force_login(self.user)

    def test_course_list(self):
        response = self.client.get(
            reverse('courses:course_list')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Database')
        self.assertNotContains(response, 'Anatomy')

    def test_course_create(self):
        response = self.client.post(
            reverse('courses:course_create'),
            {'name': 'Software Engineering'}
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Course.objects.filter(
                user=self.user,
                name='Software Engineering'
            ).exists()
        )

    def test_course_update(self):
        response = self.client.post(
            reverse('courses:course_update',
                    args=[self.course.pk]),
            {'name': 'Advanced Database'}
        )

        self.assertEqual(response.status_code, 302)

        self.course.refresh_from_db()
        self.assertEqual(
            self.course.name, 'Advanced Database'
        )

    def test_course_delete(self):
        response = self.client.post(
            reverse('courses:course_delete',
                    args=[self.course.pk])
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            Course.objects.filter(pk=self.course.pk).exists()
        )

        self.assertFalse(
            LectureNote.objects.filter(pk=self.lecture.pk).exists()
        )

    def test_automatic_progress(self):
        self.assertEqual(self.lecture.progress, 40)

    def test_invalid_completed_pages(self):
        self.lecture.completed_pages = 60

        with self.assertRaises(ValidationError):
            self.lecture.save()

    def test_completed_lecture(self):
        self.lecture.completed_pages = 50
        self.lecture.save()

        self.assertEqual(self.lecture.progress, 100)

    def test_lecture_without_pages(self):
        lecture = LectureNote.objects.create(
            course=self.course,
            title='Lecture 2',
            progress=75
        )

        self.assertEqual(lecture.progress, 75)

    def test_lecture_create(self):
        response = self.client.post(
            reverse('courses:lecture_create',
                    args=[self.course.pk]),
            {
                'title': 'Lecture 3',
                'page_count': 50,
                'completed_pages': 10,
                'progress': 0
            }
        )

        self.assertEqual(response.status_code, 302)

        lecture = LectureNote.objects.get(
            course=self.course,
            title='Lecture 3'
        )

        self.assertEqual(lecture.progress, 20)

    def test_lecture_update(self):
        response = self.client.post(
            reverse('courses:lecture_update',
                    args=[self.lecture.pk]),
            {
                'title': 'Lecture 1',
                'page_count': 50,
                'completed_pages': 30,
                'progress': 40
            }
        )

        self.assertEqual(response.status_code, 302)

        self.lecture.refresh_from_db()
        self.assertEqual(self.lecture.progress, 60)

    def test_lecture_delete(self):
        response = self.client.post(
            reverse('courses:lecture_delete',
                    args=[self.lecture.pk])
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            LectureNote.objects.filter(pk=self.lecture.pk).exists()
        )

    def test_other_user_course_access(self):
        for url_name in [
            'course_detail',
            'course_update',
            'course_delete',
            'lecture_create'
        ]:
            response = self.client.get(
                reverse(
                    f'courses:{url_name}',
                    args=[self.other_course.pk]
                )
            )

            self.assertEqual(response.status_code, 404)

    def test_other_user_lecture_access(self):
        lecture = LectureNote.objects.create(
            course=self.other_course,
            title='Private Lecture'
        )

        for url_name in [
            'lecture_update',
            'lecture_delete'
        ]:
            response = self.client.get(
                reverse(
                    f'courses:{url_name}',
                    args=[lecture.pk]
                )
            )

            self.assertEqual(response.status_code, 404)

            response = self.client.post(
                reverse(
                    f'courses:{url_name}',
                    args=[lecture.pk]
                ),
                {'title': 'Changed', 'progress': 0}
            )

            self.assertEqual(response.status_code, 404)

    def test_login_required(self):
        self.client.logout()

        response = self.client.get(
            reverse('courses:course_list')
        )

        self.assertEqual(response.status_code, 302)

    def test_bulk_lecture_creation(self):
        response = self.client.post(reverse('courses:lecture_bulk', args=[self.course.pk]), {'titles': 'New A\nNew B'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.course.lecture_notes.filter(title__in=['New A', 'New B']).count(), 2)

    def test_bulk_lecture_other_user(self):
        response = self.client.post(reverse('courses:lecture_bulk', args=[self.other_course.pk]), {'titles': 'Private'})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(self.other_course.lecture_notes.exists())


    def test_inline_progress_preserves_other_fields(self):
        self.lecture.estimated_minutes = 60
        self.lecture.save()
        r = self.client.post(reverse('courses:lecture_progress', args=[self.lecture.pk]), {'amount': 30})
        self.assertEqual(r.status_code, 302)
        self.lecture.refresh_from_db()
        self.assertEqual(self.lecture.progress, 60)
        self.assertEqual(self.lecture.title, 'Lecture 1')
        self.assertEqual(self.lecture.estimated_minutes, 60)

    def test_inline_progress_rejects_invalid_amount(self):
        self.client.post(reverse('courses:lecture_progress', args=[self.lecture.pk]), {'amount': 51})
        self.lecture.refresh_from_db()
        self.assertEqual(self.lecture.progress, 40)

    def test_inline_progress_other_user(self):
        note = LectureNote.objects.create(course=self.other_course, title='Private')
        r = self.client.post(reverse('courses:lecture_progress', args=[note.pk]), {'amount': 100})
        self.assertEqual(r.status_code, 404)
        note.refresh_from_db()
        self.assertEqual(note.progress, 0)
