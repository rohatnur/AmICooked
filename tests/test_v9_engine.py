"""Regression coverage for preferred courses and minute-aware scheduling."""
from datetime import date, timedelta
import unittest
from collections import defaultdict
from planner.engine import allocate, CURRENT_RULE, task_page_range

DAYS=[date(2026,11,29)+timedelta(days=i) for i in range(14)]
def note(i,course,deadline=None,remaining=100,**kw):
    return dict(id=i,course_id=course,remaining=remaining,deadlines=[] if deadline is None else [DAYS[deadline]],**kw)

class V9EngineTests(unittest.TestCase):
    def test_preferred_later_exam_can_go_first_if_safe(self):
        ns=[note(1,1,5),note(2,2,7,priority=0),note(3,2,7,priority=0)]
        tasks,_=allocate(ns,DAYS,lambda d:1)
        self.assertEqual(tasks[0]['lecture_id'],2)
        for n in ns:
            self.assertEqual(sum(t['units'] for t in tasks if t['lecture_id']==n['id'] and t['date']<n['deadlines'][0]),100)

    def test_near_critical_exam_overrides_preference(self):
        ns=[note(1,1,1),note(2,2,7,priority=0)]
        tasks,_=allocate(ns,DAYS,lambda d:1)
        self.assertEqual(tasks[0]['lecture_id'],1)

    def test_unknown_duration_respects_minutes(self):
        tasks,_=allocate([note(1,1)],DAYS,lambda d:2,lambda d:30)
        self.assertEqual([t['units'] for t in tasks],[50,50])

    def test_legacy_unknown_duration_keeps_original_rule(self):
        tasks,_=allocate([note(1,1)],DAYS,lambda d:2,lambda d:30,rule='1.3')
        self.assertEqual([t['units'] for t in tasks],[100])

    def test_natural_lecture_order(self):
        ns=[note(1,1,lecture_label='Lecture 10'),note(2,1,lecture_label='Lecture 2'),note(3,1,lecture_label='Lecture 1')]
        tasks,_=allocate(ns,DAYS,lambda d:1)
        self.assertEqual([t['lecture_id'] for t in tasks],[3,2,1])

    def test_large_note_page_intervals_and_minute_cost(self):
        n=note(1,1,remaining=100,page_count=301,completed_pages=2,estimated_minutes=301)
        tasks,remaining=allocate([n],DAYS,lambda d:2,lambda d:30)
        intervals=[task_page_range(n,t['target_progress'],t['units']) for t in tasks]
        self.assertEqual(intervals[0]['first_page'],3)
        self.assertEqual(intervals[-1]['last_page'],301)
        self.assertEqual(sum(x['pages_to_study'] for x in intervals),299)
        self.assertTrue(all(x['pages_to_study']<=30 for x in intervals))
        self.assertEqual(remaining,{1:0})

    def test_shared_capacity_and_off_days_with_preferences(self):
        ns=[note(1,1,3),note(2,2,4,priority=0),note(3,2,4,priority=0),note(4,3)]
        tasks,_=allocate(ns,DAYS,lambda d:0 if d==DAYS[1] else 1)
        self.assertFalse(any(t['date']==DAYS[1] for t in tasks))
        for n in ns[:3]:
            self.assertEqual(sum(t['units'] for t in tasks if t['lecture_id']==n['id'] and t['date']<n['deadlines'][0]),100)
        totals=defaultdict(int)
        for t in tasks: totals[t['date']]+=t['units']
        self.assertTrue(all(x<=100 for x in totals.values()))
