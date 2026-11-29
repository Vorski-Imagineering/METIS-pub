import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import triage
from triage import Item

TODAY = date(2026, 11, 30)


def item(name, tier_kind, estimate=45, due=None):
    """Build an Item that falls in the named tier."""
    kw = dict(action_id=hash(name) % 10000, name=name, url=None, quest_id=None, quest_name=None,
              due=due, step_slug="to-do", commitment=False, waiting_on=[], focus=False, estimate_min=estimate)
    if tier_kind == 0:
        kw.update(commitment=True, due=due or TODAY)
    elif tier_kind == 1:
        kw.update(due=due or date(2026, 11, 29))
    elif tier_kind == 2:
        kw.update(commitment=True)
    elif tier_kind == 3:
        kw.update(step_slug="waiting", due=due or TODAY, estimate_min=10)
    elif tier_kind == 4:
        kw.update(focus=True)
    return Item(**kw)


class TriageTests(unittest.TestCase):
    def test_from_action_maps_fields(self):
        a = {
            "id": 12, "name": "Send budget", "url": "https://x/12", "quest_id": 5, "quest_name": "Q",
            "follow_up_after": "2026-11-30", "step_slug": "to-do",
            "info_fields": {},
            "people": [{"id": 7, "name": "Ana", "step_slug": "waiting-on-them", "step_title": "Waiting on them"},
                       {"id": 8, "name": "Bo", "step_slug": "involved", "step_title": "Involved"}],
        }
        it = triage.from_action(a, {5}, commitment_ids={12})
        self.assertEqual(it.action_id, 12)
        self.assertTrue(it.commitment)
        self.assertTrue(it.focus)
        self.assertEqual(it.waiting_on, ["Ana"])
        self.assertEqual(it.due, date(2026, 11, 30))
        self.assertEqual(it.estimate_min, 45)

    def test_from_action_not_in_commitments_is_not_commitment(self):
        # A METIS field no longer counts: commitments come only from the local file.
        it = triage.from_action({"id": 1, "name": "x", "step_slug": "to-do", "info_fields": {"commitment": True}}, set())
        self.assertFalse(it.commitment)
        self.assertIsNone(it.due)
        it = triage.from_action({"id": 1, "name": "x", "step_slug": "waiting"}, set())
        self.assertEqual(it.estimate_min, 10)

    def test_tier_order(self):
        tiers = [triage.tier(item(f"t{k}", k), TODAY) for k in range(6)]
        self.assertEqual(tiers, [0, 1, 2, 3, 4, 5])

    def test_plan_fills_to_capacity(self):
        items = [item(f"a{i}", 5) for i in range(4)]
        plan = triage.plan_day(items, TODAY, 100)
        self.assertEqual(len(plan.today), 2)
        self.assertEqual(len(plan.not_today), 2)
        self.assertEqual(plan.minutes_planned, 90)
        self.assertFalse(plan.over_capacity)

    def test_tier0_always_in_and_flags_over_capacity(self):
        items = [item(f"c{i}", 0) for i in range(3)]
        plan = triage.plan_day(items, TODAY, 60)
        self.assertEqual(len(plan.today), 3)
        self.assertTrue(plan.over_capacity)

    def test_future_chase_goes_to_not_today(self):
        future = item("later chase", 3, due=date(2026, 12, 4))
        undated = Item(action_id=99, name="undated wait", url=None, quest_id=None, quest_name=None, due=None,
                       step_slug="waiting", commitment=False, waiting_on=["Ana"], focus=False, estimate_min=10)
        plan = triage.plan_day([future, undated], TODAY, 500)
        self.assertEqual(plan.today, [])
        self.assertEqual({i.name for i in plan.not_today}, {"later chase", "undated wait"})

    def test_rank_order_within_plan(self):
        items = [item("rest", 5), item("focus", 4), item("commit", 2), item("due", 1)]
        plan = triage.plan_day(items, TODAY, 1000)
        self.assertEqual([i.name for i in plan.today], ["due", "commit", "focus", "rest"])


if __name__ == "__main__":
    unittest.main()
