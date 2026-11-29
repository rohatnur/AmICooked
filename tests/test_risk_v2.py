import unittest
from types import SimpleNamespace
from planner.engine import risk_factors
from humor.services import progress_message
from humor.messages import EXTRA

class DeadlineRiskTests(unittest.TestCase):
    def test_database_reported_case(self):
        r = risk_factors(5, 336, 236, 336)
        self.assertEqual(r['score'], 70)
        self.assertEqual(r['scope_gap_percent'], 20)
        self.assertEqual(r['unplanned'], 100)

    def test_recovery_removes_deadline_floor(self):
        old = risk_factors(5,336,236,336)
        new = risk_factors(5,336,336,336)
        self.assertEqual(new['score'], 20)
        self.assertLess(new['score'],old['score'])
        self.assertEqual(new['risk_floor'],0)

    def test_no_capacity_and_all_unfinished(self):
        self.assertEqual(risk_factors(5,500,0,0)['score'],100)

    def test_pressure_and_competition_are_distinct(self):
        r=risk_factors(5,400,200,300)
        self.assertEqual((r['pressure'],r['competition']),(25,25))

    def test_monotonic_and_bounded(self):
        for remaining in (1,50,100,336,500):
            for free in (0,remaining//2,remaining):
                scores=[risk_factors(5,remaining,assigned,free)['score'] for assigned in range(remaining+1)]
                self.assertTrue(all(0<=s<=100 for s in scores))
                self.assertTrue(all(a>=b for a,b in zip(scores,scores[1:])))
        self.assertIsNone(risk_factors(0,0,0,0)['score'])
        self.assertEqual(risk_factors(5,0,0,0)['score'],0)

    def test_unset_goal_does_not_crash(self):
        for language in ('tr','en'):
            text=progress_message(SimpleNamespace(pk=1),'2026-11-30',100,None,language)
            self.assertTrue(any(text.endswith(s) for s in EXTRA[language]))
