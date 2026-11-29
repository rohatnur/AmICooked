from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from courses.models import Course,LectureNote
from .models import Exam
class ExamTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('exam-user'); self.other=get_user_model().objects.create_user('exam-other')
        self.course=Course.objects.create(user=self.user,name='Database'); self.other_course=Course.objects.create(user=self.other,name='Private')
        self.note=LectureNote.objects.create(course=self.course,title='Lecture 1'); self.other_note=LectureNote.objects.create(course=self.other_course,title='Private lecture')
        self.client.force_login(self.user)
    def data(self): return {'course':self.course.pk,'title':'Midterm','exam_datetime':timezone.localtime(timezone.now()+timedelta(days=4)).strftime('%Y-%m-%dT%H:%M'),'notes':[self.note.pk]}
    def test_create_exam(self):
        r=self.client.post(reverse('exams:add'),self.data()); self.assertEqual(r.status_code,302); self.assertEqual(Exam.objects.get().notes.count(),1)
    def test_other_owner_note_rejected(self):
        data=self.data(); data['notes']=[self.other_note.pk]; self.assertEqual(self.client.post(reverse('exams:add'),data).status_code,200); self.assertFalse(Exam.objects.exists())
    def test_same_owner_other_course_note_rejected(self):
        course=Course.objects.create(user=self.user,name='Web'); note=LectureNote.objects.create(course=course,title='HTML'); data=self.data(); data['notes']=[note.pk]; self.assertEqual(self.client.post(reverse('exams:add'),data).status_code,200); self.assertFalse(Exam.objects.exists())
    def test_private_exam(self):
        exam=Exam.objects.create(course=self.other_course,title='Private',exam_datetime=timezone.now()+timedelta(days=2))
        for url in ['exams:edit','exams:delete','analysis:detail','analysis:save']:
            self.assertEqual(self.client.post(reverse(url,args=[exam.pk])).status_code,404)


    def test_course_context_on_create(self):
        url=reverse('exams:add')+'?course='+str(self.course.pk)
        r=self.client.get(url)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.context['form'].initial['course'],self.course)
        r=self.client.post(url,self.data())
        self.assertRedirects(r,reverse('courses:course_detail',args=[self.course.pk]),fetch_redirect_response=False)
