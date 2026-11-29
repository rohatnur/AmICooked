"""Live rule tests: deadlines, balance, time and actual page intervals."""
import unittest
from collections import defaultdict
from datetime import date, timedelta
from planner.engine import allocate, CURRENT_RULE, task_page_range

DAYS=[date(2026,11,29)+timedelta(days=i) for i in range(14)]
def note(i, course, deadline=None, remaining=100, **kw):
    return dict(id=i, course_id=course, remaining=remaining,
                deadlines=[DAYS[deadline]] if deadline is not None else [], **kw)

class BalancedEngineTests(unittest.TestCase):
    def plan(self, notes, capacity=lambda d:1, minutes=None):
        return allocate(notes,DAYS,capacity,minutes,rule=CURRENT_RULE)
    def test_distant_exam_interleaves_normal_work(self):
        ns=[note(1,1,6),note(2,1,6)]+[note(i,2) for i in range(3,10)]
        tasks,_=self.plan(ns)
        self.assertNotIn(tasks[0]['lecture_id'],{1,2})
        self.assertEqual(sum(t['units'] for t in tasks if t['lecture_id'] in {1,2} and t['date']<DAYS[6]),200)
    def test_two_exam_deadlines_and_normal_work(self):
        ns=[note(1,1,5),note(2,2,7),note(3,2,7),note(4,2,7),note(5,3),note(6,3)]
        tasks,_=self.plan(ns,lambda d:2)
        self.assertTrue(any(t['date']==DAYS[0] and t['lecture_id'] in {5,6} for t in tasks))
        for n in ns[:4]:
            self.assertEqual(sum(t['units'] for t in tasks if t['lecture_id']==n['id'] and t['date']<n['deadlines'][0]),100)
    def test_critical_exam_overrides_user_priority(self):
        ns=[note(1,1,2),note(2,1,2),note(3,2,priority=0)]
        tasks,_=self.plan(ns)
        self.assertEqual([t['lecture_id'] for t in tasks[:2]],[1,2])
    def test_overlapping_exam_capacity_is_shared(self):
        ns=[note(1,1,2),note(2,2,3),note(3,2,3),note(4,3)]
        tasks,_=self.plan(ns)
        self.assertEqual({t['lecture_id'] for t in tasks[:3]},{1,2,3})
    def test_off_days_change_urgency(self):
        ns=[note(1,1,3),note(2,1,3),note(3,2)]
        tasks,_=self.plan(ns,lambda d:0 if d==DAYS[1] else 1)
        self.assertEqual([t['lecture_id'] for t in tasks[:2]],[1,2])
        self.assertFalse(any(t['date']==DAYS[1] for t in tasks))
    def test_time_limits_protect_exam_and_daily_budgets(self):
        ns=[note(1,1,2,estimated_minutes=100),note(2,2,estimated_minutes=100)]
        tasks,_=self.plan(ns,lambda d:2,lambda d:50)
        self.assertEqual(sum(t['units'] for t in tasks if t['lecture_id']==1 and t['date']<DAYS[2]),100)
        by_day=defaultdict(int)
        for t in tasks: by_day[t['date']]+=t['units']
        self.assertTrue(all(v<=50 for v in by_day.values()))
    def test_regular_work_does_not_fill_spare_with_new_partial(self):
        tasks,_=self.plan([note(1,1,remaining=70),note(2,1)])
        self.assertEqual([(t['lecture_id'],t['units']) for t in tasks if t['date']==DAYS[0]],[(1,70)])
    def test_whole_note_that_fits_is_not_wasted(self):
        tasks,_=allocate([note(1,1,remaining=70),note(2,2,remaining=30),note(3,1)],DAYS,lambda d:1,rule="1.4")
        self.assertEqual(sum(t['units'] for t in tasks if t['date']==DAYS[0]),100)
    def test_normal_courses_rotate(self):
        ns=[note(i,1) for i in range(1,5)]+[note(i,2) for i in range(5,9)]
        tasks,_=self.plan(ns)
        self.assertLessEqual(next(i for i,t in enumerate(tasks) if t['lecture_id']>=5),1)
    def test_shared_note_counted_once_and_exam_day_excluded(self):
        n=note(1,1,1);n['deadlines'].append(DAYS[3]);tasks,_=self.plan([n,note(2,2)])
        self.assertEqual(sum(t['units'] for t in tasks if t['lecture_id']==1),100)
        self.assertFalse(any(t['date'] in n['deadlines'] for t in tasks if t['lecture_id']==1))
    def test_page_ranges_follow_exact_completed_pages(self):
        n=note(1,1,remaining=62,page_count=50,completed_pages=19)
        tasks,_=self.plan([n]);t=tasks[0]
        self.assertEqual(task_page_range(n,t['target_progress'],t['units']),{'first_page':20,'last_page':50,'pages_to_study':31})
    def test_multiple_page_segments_are_contiguous(self):
        n=note(1,1,page_count=40,completed_pages=0,estimated_minutes=100)
        tasks,_=self.plan([n],minutes=lambda d:50)
        ranges=[task_page_range(n,t['target_progress'],t['units']) for t in tasks]
        self.assertEqual([(r['first_page'],r['last_page']) for r in ranges],[(1,20),(21,40)])
    def test_large_page_count_exact_start(self):
        n=note(1,1,remaining=100,page_count=300,completed_pages=2)
        self.assertEqual(task_page_range(n,100,100)['first_page'],3)
    def test_percent_only_has_no_page_range(self):
        self.assertIsNone(task_page_range(note(1,1),100,100))
    def test_default_is_live_rule(self):
        ns=[note(1,1,6),note(2,2)]
        self.assertEqual(allocate(ns,DAYS,lambda d:1),self.plan(ns))
