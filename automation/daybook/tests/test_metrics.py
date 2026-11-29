import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from metrics import day_metrics, week_metrics


def ev(kind, **kw):
    return {"kind": kind, **kw}


class MetricsTests(unittest.TestCase):
    def test_metrics_typical_day(self):
        events = [ev("proposed", action_id=i) for i in (1, 2, 3, 4)]
        events += [ev("chosen", action_id=i) for i in (1, 2, 3, 5)]
        events += [ev("finished", action_id=1, estimate_min=45, actual_min=60),
                   ev("finished", action_id=2, estimate_min=30, actual_min=30),
                   ev("energy", level=3), ev("day_rating", level=2), ev("day_rating", level=4)]
        m = day_metrics(events, {1, 2, 9})
        self.assertEqual(m["proposed"], 4)
        self.assertEqual(m["chosen"], 4)
        self.assertEqual(m["planned_done"], 2)
        self.assertEqual(m["unplanned_done"], 1)
        self.assertEqual(m["hit_rate"], 0.5)
        self.assertEqual(m["triage_agreement"], 0.75)
        self.assertAlmostEqual(m["estimate_ratio"], 90 / 75)
        self.assertEqual(m["energy"], [3])
        self.assertEqual(m["day_rating"], 4)

    def test_metrics_empty_day_returns_nones(self):
        m = day_metrics([], set())
        self.assertEqual((m["proposed"], m["chosen"], m["planned_done"], m["unplanned_done"]), (0, 0, 0, 0))
        self.assertIsNone(m["hit_rate"])
        self.assertIsNone(m["triage_agreement"])
        self.assertIsNone(m["estimate_ratio"])
        self.assertIsNone(m["day_rating"])
        self.assertEqual(m["energy"], [])

    def test_duplicate_events_count_once(self):
        m = day_metrics([ev("chosen", action_id=1), ev("chosen", action_id=1)], {1})
        self.assertEqual(m["chosen"], 1)
        self.assertEqual(m["hit_rate"], 1.0)

    def test_dropped_after_chosen_is_not_planned(self):
        m = day_metrics([ev("chosen", action_id=1), ev("dropped", action_id=1)], set())
        self.assertEqual(m["chosen"], 0)

    def test_week_sums_counts_and_recomputes_ratios(self):
        busy = day_metrics([ev("proposed", action_id=1), ev("chosen", action_id=1), ev("chosen", action_id=2),
                            ev("finished", action_id=1, estimate_min=30, actual_min=60),
                            ev("energy", level=2), ev("day_rating", level=3)], {1, 9})
        quiet = day_metrics([ev("proposed", action_id=3), ev("chosen", action_id=3), ev("energy", level=4),
                             ev("energy", level=5)], {3})
        w = week_metrics([busy, quiet, day_metrics([], set())])
        self.assertEqual((w["chosen"], w["planned_done"], w["unplanned_done"], w["done"]), (3, 2, 1, 3))
        self.assertAlmostEqual(w["hit_rate"], 2 / 3)
        self.assertEqual(w["triage_agreement"], 1.0)
        self.assertEqual((w["estimate_ratio"], w["timed"]), (2.0, 1))
        self.assertEqual((w["energy_mean"], w["day_rating_mean"], w["days_rated"]), (3.67, 3.0, 1))

    def test_week_of_nothing_returns_nones(self):
        w = week_metrics([day_metrics([], set())] * 7)
        self.assertEqual((w["done"], w["hit_rate"], w["energy_mean"], w["day_rating_mean"]), (0, None, None, None))


if __name__ == "__main__":
    unittest.main()
