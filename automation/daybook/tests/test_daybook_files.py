import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import daybook_files as df

DAY = date(2026, 11, 30)


class DaybookFilesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"DAYBOOK_DIR": self.tmp.name})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_ensure_day_creates_all_sections(self):
        text = df.ensure_day(DAY).read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Monday 30 November 2026\n"))
        positions = [text.index(f"## {name}\n") for name in df.SECTIONS]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(len(df.SECTIONS), 9)

    def test_read_sections_reads_without_creating(self):
        self.assertIsNone(df.read_sections(DAY))
        self.assertFalse((Path(self.tmp.name) / "days").exists())
        df.append_section(DAY, "Learnings", ["- one", "", "- two"])
        sections = df.read_sections(DAY)
        self.assertEqual(sections["Learnings"], ["- one", "- two"])
        self.assertEqual(sections["Diary"], [])

    def test_ensure_day_leaves_existing_file(self):
        path = df.ensure_day(DAY)
        path.write_text("mine", encoding="utf-8")
        df.ensure_day(DAY)
        self.assertEqual(path.read_text(encoding="utf-8"), "mine")

    def test_append_keeps_hand_edits(self):
        path = df.ensure_day(DAY)
        path.write_text(path.read_text(encoding="utf-8").replace("## Plan\n", "## Plan\nfree text\n"), encoding="utf-8")
        df.append_section(DAY, "Plan", ["- a"])
        text = path.read_text(encoding="utf-8")
        self.assertIn("free text", text)
        plan = text.index("## Plan\n")
        self.assertLess(plan, text.index("- a"))
        self.assertLess(text.index("- a"), text.index("## Not today\n"))

    def test_append_adds_missing_section(self):
        path = df.ensure_day(DAY)
        path.write_text(path.read_text(encoding="utf-8").replace("## Diary\n", ""), encoding="utf-8")
        df.append_section(DAY, "Diary", ["felt good"])
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.rstrip().endswith("## Diary\nfelt good"))

    def test_append_unknown_section_raises(self):
        with self.assertRaises(ValueError):
            df.append_section(DAY, "Nope", ["x"])

    def test_log_and_read_events_skips_malformed(self):
        df.log_event(DAY, "proposed", action_id=1)
        df.log_event(DAY, "chosen", action_id=1)
        with (Path(self.tmp.name) / "log" / "2026-11-30.jsonl").open("a", encoding="utf-8") as f:
            f.write("{oops\n")
        df.log_event(DAY, "finished", action_id=1, actual_min=30)
        events, bad = df.read_events(DAY)
        self.assertEqual([e["kind"] for e in events], ["proposed", "chosen", "finished"])
        self.assertEqual(bad, 1)
        self.assertIn("ts", events[0])

    def test_read_events_missing_log_is_empty(self):
        self.assertEqual(df.read_events(DAY), ([], 0))

    def test_log_unknown_kind_raises(self):
        with self.assertRaises(ValueError):
            df.log_event(DAY, "bogus")

    def test_rules_seeded_once(self):
        df.ensure_rules()
        rule = Path(self.tmp.name) / "learned" / "how-i-choose.md"
        rule.write_text("my rule", encoding="utf-8")
        df.ensure_rules()
        rules = df.read_rules()
        self.assertEqual(rules["how-i-choose"], "my rule")
        self.assertEqual(set(rules), {"how-i-choose", "time", "energy", "sweeps", "promises"})

    def test_read_config_missing_says_run_setup(self):
        with self.assertRaises(FileNotFoundError) as ctx:
            df.read_config()
        self.assertIn("Run daybook-setup first", str(ctx.exception))

    def test_config_round_trip(self):
        cfg = {"holder_id": 1, "inbox_quest_id": 2, "person_id": 3, "people_journey": "action-people"}
        df.write_config(cfg)
        self.assertEqual(df.read_config(), cfg)

    def test_updates_round_trip_and_previous_date(self):
        first = df.set_update(640, "Pavel Luksha", date(2026, 11, 29))
        self.assertIsNone(first["previous"])
        again = df.set_update(640, "Pavel Luksha", date(2026, 12, 6))
        self.assertEqual(again["previous"], "2026-11-29")
        df.set_update(53, "Vladimir Dolejs", date(2026, 12, 1))
        updates = df.read_updates()
        self.assertEqual(updates[640], {"name": "Pavel Luksha", "date": date(2026, 12, 6)})
        self.assertEqual(updates[53]["date"], date(2026, 12, 1))
        text = (Path(self.tmp.name) / "updates.md").read_text(encoding="utf-8")
        self.assertIn("- Pavel Luksha (#640): 2026-12-06", text)
        self.assertEqual(text.count("(#640)"), 1)


if __name__ == "__main__":
    unittest.main()
