"""Regression tests for the reported planner pacing and display bugs."""
from collections import Counter
from datetime import date, timedelta
from random import Random
from types import SimpleNamespace
from unittest import TestCase

from planner.engine import allocate, CURRENT_RULE, deadline_gaps
from planner.presentation import group_completed_sessions, calendar_rows

DAYS = [date(2026, 11, 30) + timedelta(days=i) for i in range(14)]


def note(i, course=1, remaining=100, deadline=None, **kwargs):
    return dict(id=i, course_id=course, remaining=remaining,
                deadlines=[] if deadline is None else [DAYS[deadline]], **kwargs)


class PacedEngineTests(TestCase):
    def test_reported_two_exams_and_recovery_capacity(self):
        notes=[]
        for course,count,deadline in [(1,5,2),(2,5,7),(3,4,None),(4,5,2)]:
            for i in range(count):
                notes.append(note(len(notes)+1,course,remaining=60 if course==1 and i==0 else 100,
                                  deadline=None if course==2 and i>2 else deadline))
        # One lecture is already studied on Monday, so 4 of the 5 slots remain.
        caps=dict(zip(DAYS,[4,6,5,4,5,6,0,5,6,5,4,5,6,0]))
        tasks,left=allocate(notes,DAYS,caps.get)
        loads=Counter(t['date'] for t in tasks)
        self.assertEqual(sum(left.values()),0)
        self.assertTrue(all(v==0 for v in deadline_gaps(notes,tasks).values()))
        self.assertTrue(loads[DAYS[4]] and loads[DAYS[5]])
        self.assertFalse(loads[DAYS[6]])
        self.assertTrue(all(loads[d]<=caps[d] for d in DAYS))
        self.assertLess(loads[DAYS[2]],caps[DAYS[2]])

    def test_regular_work_uses_week_not_all_of_first_day(self):
        notes=[note(i,course=i%3) for i in range(1,13)]
        caps=lambda d: 0 if d.weekday()==6 else 6
        tasks,left=allocate(notes,DAYS,caps)
        loads=Counter(t['date'] for t in tasks)
        self.assertEqual(sum(left.values()),0)
        self.assertEqual([loads[d] for d in DAYS[:7]],[2,2,2,2,2,2,0])

    def test_critical_deadline_can_use_full_capacity(self):
        notes=[note(i,deadline=1) for i in range(1,6)]+[note(6,course=2)]
        tasks,left=allocate(notes,DAYS,lambda d:5)
        self.assertEqual({t['lecture_id'] for t in tasks if t['date']==DAYS[0]},set(range(1,6)))
        self.assertEqual(sum(left.values()),0)

    def test_no_loss_against_previous_rule_with_time_and_rest_days(self):
        rng=Random(812)
        for _ in range(80):
            notes=[note(i,course=i%4,remaining=rng.randint(1,100),deadline=rng.choice([None,2,5,8,12]),
                        estimated_minutes=rng.choice([None,30,60,90,180]),priority=rng.randint(0,1)) for i in range(1,16)]
            caps={d:rng.randint(0,5) for d in DAYS}
            mins={d:rng.choice([None,0,30,60,180]) for d in DAYS}
            old,old_left=allocate(notes,DAYS,caps.get,mins.get,rule='1.5')
            new,new_left=allocate(notes,DAYS,caps.get,mins.get,rule=CURRENT_RULE)
            self.assertLessEqual(sum(new_left.values()),sum(old_left.values()))
            old_gaps,new_gaps=deadline_gaps(notes,old),deadline_gaps(notes,new)
            self.assertTrue(all(new_gaps[k]<=gap for k,gap in old_gaps.items()))
            counts=Counter(t['date'] for t in new)
            self.assertTrue(all(counts[d]<=caps[d] for d in DAYS))
            for day in DAYS:
                if mins[day] is not None:
                    self.assertLessEqual(sum(((notes[t['lecture_id']-1]['estimated_minutes'] or 60)*t['units']+99)//100
                                             for t in new if t['date']==day),mins[day])

    def test_historical_strict_rule_is_not_changed(self):
        notes=[note(i) for i in range(1,7)]
        old,_=allocate(notes,DAYS,lambda d:6,rule='1.5')
        new,_=allocate(notes,DAYS,lambda d:6)
        self.assertEqual(len([t for t in old if t['date']==DAYS[0]]),6)
        self.assertEqual(len([t for t in new if t['date']==DAYS[0]]),1)


class CompletedDisplayTests(TestCase):
    def session(self,pk,lecture,units,pages=None,total=None,day=None):
        return SimpleNamespace(pk=pk,lecture_id=lecture,date=day or DAYS[0],units=units,
                               pages_studied=pages,total_pages_at_study=total,course_label='DB',lecture_label='Lecture')

    def test_percent_and_page_history_is_not_modified(self):
        sessions=[self.session(1,1,60),self.session(2,1,40),self.session(3,2,20,10,50),self.session(4,2,40,20,50)]
        rows=group_completed_sessions(sessions)
        self.assertEqual([(r.lecture_id,r.units,r.pages_studied) for r in rows],[(1,100,None),(2,60,30)])
        self.assertEqual([s.units for s in sessions],[60,40,20,40])
        self.assertEqual([s.pages_studied for s in sessions],[None,None,10,20])

    def test_completed_row_does_not_move_other_tasks(self):
        sessions=group_completed_sessions([self.session(1,2,100)])
        tasks=[SimpleNamespace(pk=i,lecture_id=i,completed=(i==2)) for i in range(1,4)]
        rows=calendar_rows(tasks,sessions)
        self.assertEqual([r.get('task',r.get('session')).lecture_id for r in rows],[1,2,3])
        self.assertIn('session',rows[1])

    def test_different_notes_and_dates_do_not_merge(self):
        rows=group_completed_sessions([self.session(1,1,40),self.session(2,1,20,day=DAYS[1]),
                                       self.session(3,None,20),self.session(4,None,30)])
        self.assertEqual(len(rows),4)
