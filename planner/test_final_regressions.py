"""Database/HTTP regression tests for the six requested final corrections."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import override

from achievements.models import UserAchievement
from analysis.models import Analysis
from analysis.services import evaluate
from courses.models import Course, LectureNote
from exams.models import Exam
from planner.engine import CURRENT_RULE
from planner.models import WeeklyAvailability, StudyPlan, DailyGoal
from planner.services import generate, preview
from progress.models import StudySession


class FinalRegressionTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('final-regression')
        self.course=Course.objects.create(user=self.user,name='Database')
        self.client.force_login(self.user)
        self.today=timezone.localdate()
        for day in range(7):
            WeeklyAvailability.objects.create(user=self.user,weekday=day,capacity=2)

    def notes(self,number,**kwargs):
        return [LectureNote.objects.create(course=self.course,title=f'Lecture {i+1}',**kwargs) for i in range(number)]

    def exam(self,days=3):
        return Exam.objects.create(course=self.course,title='Final',exam_datetime=timezone.now()+timedelta(days=days))

    def shape(self,plan):
        return list(plan.tasks.order_by('date','pk').values_list('pk','lecture_id','date','units','target_progress'))

    def test_completion_preserves_active_plan_all_task_ids_and_forecast(self):
        self.notes(12)
        plan,_=generate(self.user)
        shape=self.shape(plan)
        old,_=preview(self.user)
        today_tasks=list(plan.tasks.filter(date=self.today).order_by('pk'))
        self.assertTrue(today_tasks)
        task=today_tasks[-1]
        goal=DailyGoal.objects.get(user=self.user,date=self.today).units
        url=reverse('planner:complete',args=[task.pk])
        self.assertEqual(self.client.post(url).status_code,302)
        self.client.get(reverse('planner:index'))
        self.client.get(reverse('dashboard:home'))
        self.assertEqual(StudyPlan.objects.get(user=self.user,active=True).pk,plan.pk)
        self.assertEqual(self.shape(plan),shape)
        self.assertEqual(DailyGoal.objects.get(user=self.user,date=self.today).units,goal)
        task.refresh_from_db()
        self.assertTrue(task.completed)
        pending,_=preview(self.user)
        self.assertEqual(pending,[t for t in old if not(t['lecture_id']==task.lecture_id and t['date']==task.date)])
        self.client.post(url)
        self.assertEqual(StudySession.objects.filter(user=self.user).count(),1)

    def test_early_completion_keeps_original_future_task(self):
        self.notes(6)
        plan,_=generate(self.user)
        future=plan.tasks.filter(date__gt=self.today).order_by('date','pk').first()
        self.assertIsNotNone(future)
        before=self.shape(plan)
        self.client.post(reverse('planner:complete',args=[future.pk]))
        self.assertEqual(self.shape(plan),before)
        response=self.client.get(reverse('planner:index'))
        day=next(d for d in response.context['calendar'] if d['date']==future.date)
        self.assertTrue(next(t for t in day['tasks'] if t.pk==future.pk).completed)
        self.assertEqual(StudySession.objects.get(user=self.user).date,self.today)

    def test_plan_view_groups_sessions_without_deleting_history(self):
        n=self.notes(1,progress=60)[0]
        StudySession.objects.create(user=self.user,lecture=n,course_label=self.course.name,lecture_label=n.title,date=self.today,units=60)
        plan,_=generate(self.user)
        task=plan.tasks.get(lecture=n)
        self.assertEqual(task.date,self.today)
        self.client.post(reverse('planner:complete',args=[task.pk]))
        response=self.client.get(reverse('planner:index'))
        sessions=response.context['calendar'][0]['sessions']
        self.assertEqual(len(sessions),1)
        self.assertEqual(sessions[0].units,100)
        self.assertEqual(StudySession.objects.filter(user=self.user).count(),2)
        self.assertContains(response,'Work: 100%')

    def test_page_records_group_and_keep_exact_page_history(self):
        n=self.notes(1,page_count=50,completed_pages=20)[0]
        StudySession.objects.create(user=self.user,lecture=n,course_label=self.course.name,lecture_label=n.title,date=self.today,units=40,pages_studied=20,total_pages_at_study=50)
        plan,_=generate(self.user)
        self.client.post(reverse('planner:complete',args=[plan.tasks.get(lecture=n).pk]))
        response=self.client.get(reverse('planner:index'))
        sessions=response.context['calendar'][0]['sessions']
        self.assertEqual((len(sessions),sessions[0].pages_studied,sessions[0].units),(1,50,100))
        self.assertEqual(list(StudySession.objects.filter(user=self.user).order_by('pk').values_list('pages_studied',flat=True)),[20,30])

    def test_capacity_change_regenerates_and_comeback_is_automatic(self):
        self.notes(3)
        exam=self.exam(days=1)
        WeeklyAvailability.objects.filter(user=self.user).update(capacity=1)
        plan,_=generate(self.user)
        self.assertEqual(Analysis.objects.filter(exam=exam).last().score,100)
        self.client.post(reverse('planner:override'),{'date':self.today.isoformat(),'capacity':3,'minutes':''})
        self.assertNotEqual(StudyPlan.objects.get(user=self.user,active=True).pk,plan.pk)
        self.assertEqual(evaluate(exam)['score'],30)
        self.assertEqual(Analysis.objects.filter(exam=exam).last().score,30)
        self.assertTrue(UserAchievement.objects.filter(user=self.user,achievement__key='comeback').exists())

    def test_progress_updates_risk_without_opening_analysis(self):
        n=self.notes(1)[0]
        exam=self.exam(days=1)
        plan,_=generate(self.user)
        self.assertEqual(Analysis.objects.filter(exam=exam).last().score,30)
        self.client.post(reverse('planner:complete',args=[plan.tasks.get(lecture=n).pk]))
        self.assertEqual(Analysis.objects.filter(exam=exam).last().score,0)
        self.assertTrue(UserAchievement.objects.filter(user=self.user,achievement__key='comeback').exists())

    def test_scenario_preview_does_not_save_risk_but_apply_does(self):
        self.notes(3)
        exam=self.exam(days=1)
        WeeklyAvailability.objects.filter(user=self.user).update(capacity=1)
        generate(self.user)
        count=Analysis.objects.filter(exam=exam).count()
        url=reverse('simulation:index')
        data={'extra':2,'action':'preview'}
        response=self.client.post(url,data)
        self.assertEqual(response.status_code,200)
        self.assertEqual(Analysis.objects.filter(exam=exam).count(),count)
        self.assertFalse(UserAchievement.objects.filter(user=self.user,achievement__key='comeback').exists())
        data.update(action='apply',preview_token=response.context['preview_token'])
        self.assertEqual(self.client.post(url,data).status_code,302)
        self.assertEqual(Analysis.objects.filter(exam=exam).last().score,30)
        self.assertTrue(UserAchievement.objects.filter(user=self.user,achievement__key='comeback').exists())

    def test_exam_delete_links_confirmation_and_preserved_notes(self):
        n=self.notes(1)[0]
        exam=self.exam()
        plan,_=generate(self.user)
        delete=reverse('exams:delete',args=[exam.pk])
        for name in ('exams:edit','analysis:detail'):
            self.assertContains(self.client.get(reverse(name,args=[exam.pk])),delete)
        self.assertContains(self.client.get(delete),'Confirm delete')
        self.assertTrue(Exam.objects.filter(pk=exam.pk).exists())
        self.client.post(reverse('planner:complete',args=[plan.tasks.get(lecture=n).pk]))
        count=StudySession.objects.filter(user=self.user).count()
        self.assertEqual(self.client.post(delete).status_code,302)
        self.assertFalse(Exam.objects.filter(pk=exam.pk).exists())
        self.assertTrue(LectureNote.objects.filter(pk=n.pk).exists())
        self.assertEqual(StudySession.objects.filter(user=self.user).count(),count)
        self.assertTrue(Analysis.objects.filter(user=self.user,exam__isnull=True).exists())

    def test_english_and_turkish_labels(self):
        exam=self.exam()
        with override('en'):
            self.assertContains(self.client.get(reverse('planner:index'),HTTP_ACCEPT_LANGUAGE='en'),'Set Study Routine')
            self.assertContains(self.client.get(reverse('exams:edit',args=[exam.pk]),HTTP_ACCEPT_LANGUAGE='en'),'Delete Exam')
        # Translation catalog is compiled and checked directly; locale middleware
        # can choose the saved user language instead of the override.
        from django.utils.translation import gettext
        with override('tr'):
            self.assertEqual(gettext('Set Study Routine'),'Çalışma Düzenini Ayarla')
            self.assertEqual(gettext('Delete Exam'),'Sınavı Sil')
