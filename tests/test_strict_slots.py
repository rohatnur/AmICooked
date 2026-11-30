import unittest
from datetime import date,timedelta
from collections import defaultdict
from random import Random
from planner.engine import allocate

DAYS=[date(2026,11,29)+timedelta(days=i) for i in range(14)]
def note(i, remaining=100, deadline=None, **extra):
    return dict(id=i,course_id=i%3,remaining=remaining,deadlines=[DAYS[deadline]] if deadline else [],**extra)

class StrictSlotsTests(unittest.TestCase):
    def test_reported_five_note_problem(self):
        notes=[note(1),note(2,36,5),note(3,100,5),note(4,38,7),note(5,100,7)]
        tasks,left=allocate(notes,DAYS,lambda d:3,rule="1.5")
        self.assertEqual(len([t for t in tasks if t['date']==DAYS[0]]),3)
        self.assertTrue(all(not x for x in left.values()))
    def test_partial_note_consumes_full_slot(self):
        tasks,_=allocate([note(1,10),note(2,20)],DAYS,lambda d:1)
        self.assertEqual(len(tasks),2)
        self.assertNotEqual(tasks[0]['date'],tasks[1]['date'])
    def test_deadline_forecast_counts_partial_notes_as_slots(self):
        tasks,_=allocate([note(1,20,1),note(2,20,1),note(3,priority=0)],DAYS,lambda d:2)
        self.assertEqual({t['lecture_id'] for t in tasks if t['date']==DAYS[0]},{1,2})
    def test_random_daily_limits(self):
        rng=Random(42)
        for _ in range(500):
            notes=[note(i,rng.randint(1,100),rng.choice([None,2,4,7]),estimated_minutes=rng.randint(10,150)) for i in range(1,15)]
            caps={d:rng.randint(0,4) for d in DAYS}; mins={d:rng.choice([None,0,30,90,180]) for d in DAYS}
            tasks,_=allocate(notes,DAYS,caps.get,mins.get)
            by_day=defaultdict(list)
            for t in tasks: by_day[t['date']].append(t)
            for d,ts in by_day.items():
                self.assertLessEqual(len(ts),caps[d]); self.assertEqual(len(ts),len({t['lecture_id'] for t in ts}))
                if mins[d] is not None:
                    self.assertLessEqual(sum((notes[t['lecture_id']-1]['estimated_minutes']*t['units']+99)//100 for t in ts),mins[d])
