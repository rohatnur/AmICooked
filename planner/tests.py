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


    def test_dashboard_completion_returns_to_dashboard(self):
        plan,_=generate(self.user)
        r=self.client.post(reverse('planner:complete',args=[plan.tasks.first().pk]),{'return_to':'dashboard','actual_minutes':30})
        self.assertRedirects(r,reverse('dashboard:home'),fetch_redirect_response=False)
        self.lecture.refresh_from_db()
        self.assertEqual(self.lecture.progress,100)
        self.assertEqual(StudySession.objects.get(user=self.user).actual_minutes,30)

    def test_priority_can_be_set_and_cleared_in_planner(self):
        url=reverse('planner:generate')
        self.assertEqual(self.client.post(url,{'priority':self.course.pk}).status_code,302)
        self.assertEqual(StudyPlan.objects.get(user=self.user,active=True).priority,self.course)
        self.assertEqual(self.client.post(url,{'priority':''}).status_code,302)
        self.assertIsNone(StudyPlan.objects.get(user=self.user,active=True).priority)

    def test_priority_cannot_reference_another_user_course(self):
        other=get_user_model().objects.create_user('priority-other')
        foreign=Course.objects.create(user=other,name='Foreign')
        self.assertEqual(self.client.post(reverse('planner:generate'),{'priority':foreign.pk}).status_code,302)
        self.assertFalse(StudyPlan.objects.filter(user=self.user).exists())

    def test_prune_preserves_actual_sessions_and_daily_goals(self):
        plan,_=generate(self.user)
        self.client.post(reverse('planner:complete',args=[plan.tasks.first().pk]),{'actual_minutes':45})
        session=StudySession.objects.get(user=self.user)
        goal=DailyGoal.objects.get(user=self.user,date=timezone.localdate())
        for i in range(7): generate(self.user)
        self.assertEqual(StudyPlan.objects.filter(user=self.user).count(),5)
        self.assertFalse(StudyPlan.objects.filter(pk=plan.pk).exists())
        self.assertEqual(StudySession.objects.get(pk=session.pk).actual_minutes,45)
        self.assertEqual(DailyGoal.objects.get(pk=goal.pk).units,100)
        response=self.client.get(reverse('planner:index'))
        self.assertEqual(response.context['calendar'][0]['sessions'][0].pk,session.pk)

    def test_future_task_can_be_completed_early(self):
        other=LectureNote.objects.create(course=self.course,title='Lecture 2')
        plan,_=generate(self.user)
        task=plan.tasks.get(lecture=other)
        self.assertGreater(task.date,timezone.localdate())
        response=self.client.get(reverse('planner:index'))
        self.assertContains(response,reverse('planner:complete',args=[task.pk]))
        self.client.post(reverse('planner:complete',args=[task.pk]),{'actual_minutes':20})
        other.refresh_from_db()
        self.assertEqual(other.progress,100)
        self.assertEqual(StudySession.objects.get(lecture=other).date,timezone.localdate())

    def test_future_dependent_part_cannot_skip_previous_work(self):
        self.lecture.estimated_minutes=120; self.lecture.save()
        WeeklyAvailability.objects.filter(user=self.user).update(minutes=60)
        plan,_=generate(self.user)
        task=plan.tasks.order_by('date').last()
        self.assertEqual(task.target_progress,100)
        self.client.post(reverse('planner:complete',args=[task.pk]))
        self.lecture.refresh_from_db()
        self.assertEqual(self.lecture.progress,0)
        self.assertFalse(StudySession.objects.filter(user=self.user).exists())


    def test_priority_is_inside_settings_on_both_pages(self):
        generate(self.user,priority=self.course.pk)
        response=self.client.get(reverse('planner:index'))
        html=response.content.decode()
        self.assertEqual(html.count('id="plan-priority"'),1)
        self.assertGreater(html.index('id="plan-priority"'),html.index('<dialog id="capacity-settings"'))
        fallback=self.client.get(reverse('planner:availability'))
        self.assertContains(fallback,'id="plan-priority"')
        self.assertEqual(fallback.context['priority_id'],self.course.pk)


class V8PlannerIntegrationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('balanced-planner-user')
        self.course=Course.objects.create(user=self.user,name='Database')
        self.note=LectureNote.objects.create(course=self.course,title='Page-based lecture',page_count=50,completed_pages=19)
        self.client.force_login(self.user)
        for day in range(7):
            WeeklyAvailability.objects.create(user=self.user,weekday=day,capacity=1)

    def test_page_range_display_and_completion_agree(self):
        plan,_=generate(self.user)
        task=plan.tasks.get(lecture=self.note)
        response=self.client.get(reverse('planner:index'))
        self.assertContains(response,'Study pages 20–50 (31 pages).')
        self.assertContains(self.client.get(reverse('dashboard:home')),'Study pages 20–50 (31 pages).')
        self.assertEqual(self.client.post(reverse('planner:complete',args=[task.pk])).status_code,302)
        self.note.refresh_from_db()
        self.assertEqual(self.note.completed_pages,50)
        self.assertEqual(self.note.progress,100)

    def test_percent_note_still_has_percent_instruction(self):
        self.note.page_count=None; self.note.completed_pages=0; self.note.progress=30; self.note.save()
        generate(self.user)
        self.assertContains(self.client.get(reverse('planner:index')),'Study from 30% to 100%.')

    def test_exam_and_scenario_use_page_instruction(self):
        from exams.models import Exam
        exam=Exam.objects.create(course=self.course,title='Final',exam_datetime=timezone.now()+timedelta(days=5))
        exam.notes.add(self.note)
        generate(self.user)
        self.assertContains(self.client.get(reverse('analysis:detail',args=[exam.pk])),'Study pages 20–50 (31 pages).')
        self.assertContains(self.client.post(reverse('simulation:index'),{'extra':0,'action':'preview'}),'Study pages 20–50 (31 pages).')

    def test_rule_upgrade_preserves_history_and_matches_preview(self):
        from .services import ensure_current
        from .engine import CURRENT_RULE
        old,_=generate(self.user)
        old.snapshot['rule']='1.2'; old.save(update_fields=['snapshot'])
        plan=ensure_current(self.user)
        self.assertNotEqual(old.pk,plan.pk)
        self.assertTrue(StudyPlan.objects.filter(pk=old.pk,active=False).exists())
        self.assertEqual(plan.snapshot['rule'],CURRENT_RULE)
        tasks,_=preview(self.user)
        self.assertEqual([(t.lecture_id,t.date,t.units,t.target_progress) for t in plan.tasks.order_by('pk')],[(t['lecture_id'],t['date'],t['units'],t['target_progress']) for t in tasks if t['date']<timezone.localdate()+timedelta(days=7)])

    def test_menu_and_history_copy(self):
        generate(self.user)
        response=self.client.get(reverse('planner:index'))
        self.assertContains(response,'class="menu-symbol">☰</span>')
        self.assertNotContains(response,'Only the five most recent plans are kept.')
        self.assertNotContains(response,'Your actual study history is kept separately.')


class V9PlannerIntegrationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('v9-planner-user')
        self.course=Course.objects.create(user=self.user,name='Database')
        self.client.force_login(self.user)
        for day in range(7):
            WeeklyAvailability.objects.create(user=self.user,weekday=day,capacity=2)

    def test_page_progress_below_one_percent_is_recorded(self):
        note=LectureNote.objects.create(course=self.course,title='Large note',page_count=300)
        self.client.post(reverse('courses:lecture_progress',args=[note.pk]),{'amount':1})
        note.refresh_from_db()
        self.assertEqual(note.progress,0)
        session=StudySession.objects.get(user=self.user,lecture=note)
        self.assertEqual(session.pages_studied,1)
        self.assertEqual(session.total_pages_at_study,300)
        self.assertContains(self.client.get(reverse('progress:index')),'1 page')

    def test_goal_updates_when_daily_capacity_changes(self):
        from exams.models import Exam
        for i in range(3): LectureNote.objects.create(course=self.course,title=f'Lecture {i}')
        Exam.objects.create(course=self.course,title='Tomorrow',exam_datetime=timezone.now()+timedelta(days=1))
        plan,_=generate(self.user)
        self.client.post(reverse('planner:complete',args=[plan.tasks.first().pk]))
        self.client.post(reverse('planner:override'),{'date':timezone.localdate().isoformat(),'capacity':3,'minutes':''})
        goal=DailyGoal.objects.get(user=self.user,date=timezone.localdate())
        self.assertEqual(goal.units,300)
        self.assertEqual(StudySession.objects.filter(user=self.user).count(),1)

    def test_history_section_removed_without_removing_sessions(self):
        LectureNote.objects.create(course=self.course,title='Lecture')
        plan,_=generate(self.user)
        self.client.post(reverse('planner:complete',args=[plan.tasks.first().pk]))
        self.assertNotContains(self.client.get(reverse('planner:index')),'Plan history')
        self.assertEqual(StudySession.objects.filter(user=self.user).count(),1)

    def test_automatic_replan_preserves_target_for_reality_check(self):
        from exams.models import Exam
        for i in range(2): LectureNote.objects.create(course=self.course,title=f'Lecture {i}',estimated_minutes=60)
        Exam.objects.create(course=self.course,title='Tomorrow',exam_datetime=timezone.now()+timedelta(days=1))
        WeeklyAvailability.objects.filter(user=self.user).update(minutes=120)
        plan,_=generate(self.user)
        self.client.post(reverse('planner:complete',args=[plan.tasks.first().pk]),{'actual_minutes':120})
        self.assertEqual(DailyGoal.objects.get(user=self.user,date=timezone.localdate()).units,200)

    def test_partial_work_consumes_one_daily_slot(self):
        from .services import remaining_today
        note=LectureNote.objects.create(course=self.course,title='Partial')
        StudySession.objects.create(user=self.user,lecture=note,course_label=self.course.name,lecture_label=note.title,date=timezone.localdate(),units=10)
        StudySession.objects.create(user=self.user,lecture=note,course_label=self.course.name,lecture_label=note.title,date=timezone.localdate(),units=10)
        for i in range(3): LectureNote.objects.create(course=self.course,title=f'Extra {i}')
        self.assertEqual(remaining_today(self.user,capacities(self.user)),100)
        tasks,_=preview(self.user)
        self.assertLessEqual(len([t for t in tasks if t['date']==timezone.localdate()]),1)
