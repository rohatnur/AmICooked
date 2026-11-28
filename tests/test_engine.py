import unittest
from datetime import date,timedelta
from planner.engine import allocate,risk_factors
from humor.services import joke,stable_key

START=date(2026,11,28)
DAYS=[START+timedelta(days=i) for i in range(7)]
def note(id,remaining=100,deadline=None,**kw):
    return dict(id=id,remaining=remaining,deadlines=[deadline] if deadline else [],**kw)

class EngineTests(unittest.TestCase):
    def test_no_tasks_on_off_day(self):
        tasks,remaining=allocate([note(1)],DAYS,lambda day:0)
        self.assertEqual(tasks,[]); self.assertEqual(remaining,{1:100})
    def test_limit_and_partial_notes(self):
        tasks,remaining=allocate([note(1,60),note(2,70)],DAYS[:1],lambda day:1)
        self.assertEqual(sum(t['units'] for t in tasks),100)
        self.assertEqual(sum(remaining.values()),30)
    def test_override(self):
        tasks,_=allocate([note(i) for i in range(5)],DAYS[:3],lambda d:0 if d==DAYS[1] else 1)
        self.assertEqual([t['date'] for t in tasks],[DAYS[0],DAYS[2]])
    def test_deadline_priority(self):
        tasks,_=allocate([note(1,100,DAYS[4]),note(2,100,DAYS[2])],DAYS[:1],lambda d:1)
        self.assertEqual(tasks[0]['lecture_id'],2)
    def test_shared_note_not_double_counted(self):
        n=dict(id=1,remaining=100,deadlines=[DAYS[2],DAYS[4]])
        tasks,_=allocate([n],DAYS,lambda d:3)
        self.assertEqual(sum(t['units'] for t in tasks),100)
    def test_exam_date_excluded(self):
        tasks,_=allocate([note(1,100,DAYS[0])],DAYS[:1],lambda d:2)
        self.assertEqual(tasks,[])
    def test_normal_work_gets_space(self):
        tasks,_=allocate([note(1,100,DAYS[2]),note(2)],DAYS[:1],lambda d:2)
        self.assertEqual(sum(t['units'] for t in tasks if t['lecture_id']==2),100)
    def test_explicit_course_priority(self):
        tasks,_=allocate([note(1,100,DAYS[2],priority=1),note(2,100,DAYS[4],priority=0)],DAYS[:1],lambda d:1)
        self.assertEqual(tasks[0]["lecture_id"],2)
    def test_optional_minutes(self):
        tasks,_=allocate([note(1,estimated_minutes=120)],DAYS[:1],lambda d:2,lambda d:30)
        self.assertEqual(tasks[0]['units'],25)
    def test_zero_minutes(self):
        tasks,_=allocate([note(1)],DAYS[:1],lambda d:2,lambda d:0)
        self.assertEqual(tasks,[])
    def test_fractional_capacity_after_progress(self):
        tasks,_=allocate([note(1)],DAYS[:1],lambda d:0.35)
        self.assertEqual(tasks[0]['units'],35)
    def test_page_rounding_does_not_exceed_budget(self):
        tasks,_=allocate([note(1,56,page_count=45)],DAYS[:1],lambda d:0.01)
        self.assertEqual(tasks,[])
    def test_risk_matches_design_example(self):
        r=risk_factors(10,600,400,500)
        self.assertEqual(r['score'],44)
        self.assertEqual(r['competition'],17)
    def test_risk_empty_and_done(self):
        self.assertIsNone(risk_factors(0,0,0,0)['score'])
        self.assertEqual(risk_factors(5,0,0,0)['score'],0)
    def test_risk_changes_with_capacity(self):
        self.assertGreater(risk_factors(5,500,100,100)['score'],risk_factors(5,500,400,400)['score'])
    def test_jokes_deterministic_and_bilingual(self):
        key=stable_key(1,'exam',80)
        self.assertEqual(joke(80,key),joke(80,key))
        self.assertNotEqual(joke(80,key),joke(80,key,'tr'))
        self.assertGreater(len(set(joke(80,i) for i in range(100))),90)

if __name__=='__main__': unittest.main()
