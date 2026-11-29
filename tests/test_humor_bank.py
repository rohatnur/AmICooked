import unittest
from types import SimpleNamespace
from humor import messages as m
from humor.services import joke, daily_message, progress_message, scenario_message, FOLLOW

class HumorBankTests(unittest.TestCase):
    def test_banks_have_unique_nonempty_messages(self):
        for language in ('tr', 'en'):
            all_messages = [s for pool in (m.LOW,m.MID,m.HIGH,m.DONE,m.PART,m.ZERO,m.OFF,m.EXTRA,m.BETTER,m.WORSE,m.SAME) for s in pool[language]]
            self.assertGreaterEqual(len(all_messages), 200)
            self.assertEqual(len(all_messages), len(set(all_messages)))
            self.assertTrue(all(s.strip() for s in all_messages))
    def test_risk_boundaries(self):
        for language in ('tr','en'):
            for score,pool in ((0,m.LOW),(30,m.LOW),(31,m.MID),(60,m.MID),(61,m.HIGH),(100,m.HIGH)):
                self.assertIn(joke(score,0,language),pool[language])
    def test_daily_states(self):
        user=SimpleNamespace(pk=7)
        for language in ('tr','en'):
            for actual,goal,pool in ((0,0,m.OFF),(0,100,m.ZERO),(50,100,m.PART),(100,100,m.DONE),(200,100,m.EXTRA),(100,0,m.EXTRA)):
                text=progress_message(user,'2026-11-29',actual,goal,language)
                self.assertTrue(any(text.endswith(s) for s in pool[language]))
                self.assertEqual(text,daily_message(user,'2026-11-29',actual,goal,language))
    def test_scenario_states(self):
        for language in ('tr','en'):
            for rows,comparison,pool in (([{'delta':-2}],(10,5),m.BETTER),([{'delta':2}],(10,5),m.WORSE),([{'delta':0}],(10,10),m.SAME),([], (10,15),m.WORSE),([{'delta':None}],(10,5),m.BETTER)):
                self.assertIn(scenario_message(rows,comparison,language),pool[language])
    def test_risk_variation(self):
        for language in ('tr','en'):
            self.assertEqual(len({joke(90,i,language) for i in range(100)}),100)
