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

    def test_recovery_is_preview_only(self):
        from .services import upcoming_results, recovery
        from planner.models import DateOverride, StudyPlan
        for i in range(5): LectureNote.objects.create(course=self.course,title=f'Note {i}')
        for day in range(7): WeeklyAvailability.objects.create(user=self.user,weekday=day,capacity=1)
        suggestion=recovery(self.user,self.exam,upcoming_results(self.user))
        self.assertIsNotNone(suggestion)
        self.assertEqual(suggestion['extra'],1)
        self.assertFalse(DateOverride.objects.filter(user=self.user).exists())
        self.assertFalse(StudyPlan.objects.filter(user=self.user).exists())

    def test_recovery_respects_off_days(self):
        from .services import upcoming_results, recovery
        LectureNote.objects.create(course=self.course,title='A')
        self.assertIsNone(recovery(self.user,self.exam,upcoming_results(self.user)))

    def test_dashboard_uses_highest_upcoming_risk(self):
        LectureNote.objects.create(course=self.course,title='Done',progress=100)
        other=Course.objects.create(user=self.user,name='Other course')
        LectureNote.objects.create(course=other,title='Unfinished')
        exam=Exam.objects.create(course=other,title='Later',exam_datetime=timezone.now()+timedelta(days=5))
        response=self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context['riskiest'],exam)
        self.assertEqual(response.context['urgent'],self.exam)

    def test_exam_detail_contains_scope_and_plan(self):
        LectureNote.objects.create(course=self.course,title='Scope note')
        response=self.client.get(reverse('analysis:detail',args=[self.exam.pk]))
        self.assertContains(response,'Scope note')
        self.assertContains(response,'Exam study schedule')

    def test_recovery_can_increase_minutes_without_changing_note_limit(self):
        from .services import upcoming_results,recovery
        LectureNote.objects.create(course=self.course,title='Long note',estimated_minutes=180)
        for d in range(7): WeeklyAvailability.objects.create(user=self.user,weekday=d,capacity=2,minutes=30)
        result=recovery(self.user,self.exam,upcoming_results(self.user))
        self.assertIsNotNone(result)
        self.assertEqual(result['extra'],0)
        self.assertGreater(result['extra_minutes'],0)
        self.assertEqual(WeeklyAvailability.objects.get(user=self.user,weekday=0).minutes,30)

    def test_deadline_gap_risk_and_recovery_score(self):
        notes=[LectureNote.objects.create(course=self.course,title=f'Note {i}',progress=p) for i,p in enumerate((100,44,20,0,0))]
        day=timezone.localdate()
        tasks=[{'lecture_id':n.pk,'units':100-n.progress,'date':day} for n in notes[1:4]]
        result=evaluate(self.exam,tasks,capacity=lambda d: 3)
        self.assertEqual(result['score'],70)
        self.assertEqual(result['scope_gap_percent'],20)
        tasks.append({'lecture_id':notes[4].pk,'units':100,'date':day})
        recovered=evaluate(self.exam,tasks,capacity=lambda d: 3)
        self.assertEqual(recovered['score'],20)
        self.assertEqual(recovered['unplanned'],0)

    def test_detail_saves_risk_automatically_without_duplicate(self):
        LectureNote.objects.create(course=self.course,title='A')
        url=reverse('analysis:detail',args=[self.exam.pk])
        self.client.get(url)
        self.client.get(url)
        self.assertEqual(Analysis.objects.filter(user=self.user,exam=self.exam).count(),1)
        self.assertNotContains(self.client.get(url),'Save analysis')

    def test_recovery_complete_has_no_scenario_button(self):
        LectureNote.objects.create(course=self.course,title='Done',progress=100)
        response=self.client.get(reverse('analysis:detail',args=[self.exam.pk]))
        self.assertContains(response,'The remaining exam work fits your current plan.')
        self.assertNotContains(response,'Review and apply scenario')
        self.assertNotContains(response,'No saved analyses.')
