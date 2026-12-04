import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "dayplan_html.py"
DAY = "2026-12-03"


class PreviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "daybook"
        (self.root / "days").mkdir(parents=True)
        self.out = Path(self.tmp.name) / "page.html"
        self.proposal = Path(self.tmp.name) / "plan.json"

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def run_preview(self, payload):
        self.proposal.write_text(json.dumps(payload))
        env = dict(os.environ, DAYBOOK_DIR=str(self.root), METIS_ENV_FILE=os.devnull)
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--date", DAY, "--preview", str(self.proposal),
             "--out", str(self.out), "--no-locations"],
            capture_output=True, text=True, env=env)

    def test_shows_unsaved_plan_and_leaves_daybook_untouched(self):
        before = self.snapshot()
        result = self.run_preview({
            "today": [12], "names": {"12": "Write the venue note"}, "goal": "Ship the note",
            "blocks": [{"start": "11:00", "end": "12:00", "action_ids": [12]}]})
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.out.read_text()
        for text in ("Write the venue note", "11:00", "Ship the note", "Preview, not saved"):
            self.assertIn(text, page)
        self.assertEqual(self.snapshot(), before)

    def test_saved_goal_and_ticks_carry_into_preview(self):
        (self.root / "days" / f"{DAY}.md").write_text(
            "# Thursday\n\n## Goal\nSaved goal\n\n## Plan\n- [x] Old item (#7)\n\n## Blocks\n\n## Log\n")
        before = self.snapshot()
        result = self.run_preview({"today": [7, 12], "names": {"7": "Old item", "12": "New item"}})
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.out.read_text()
        self.assertIn("Saved goal", page)
        self.assertIn("1 of 2 done", page)
        self.assertEqual(self.snapshot(), before)

    def test_every_item_shows_its_current_date_in_small_letters(self):
        (self.root / "days" / f"{DAY}.proposal.json").write_text(json.dumps({"today": [
            {"action_id": 12, "name": "Late one", "due": "2026-12-01"},
            {"action_id": 13, "name": "Today one", "due": "2026-12-03"},
            {"action_id": 14, "name": "Later one", "due": "2026-12-09"},
            {"action_id": 15, "name": "Open one", "due": None}], "not_today": [], "overdue": []}))
        result = self.run_preview({"today": [12, 13, 15], "not_today": [14]})
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.out.read_text()
        for cls, text in (("due late1", "due 1 Dec · 2 days late"), ("due now", "due today"),
                          ("due", "due 9 Dec"), ("due", "no date")):
            self.assertIn(f'<small class="{cls}">{text}</small>', page)

    def test_lateness_colour_steps_up_with_days_late(self):
        dues = {21: "2026-12-02", 22: "2026-11-30", 23: "2026-11-27", 24: "2026-11-26"}  # 1, 3, 6, 7 days
        (self.root / "days" / f"{DAY}.proposal.json").write_text(json.dumps({"today": [
            {"action_id": i, "name": f"Item {i}", "due": d} for i, d in dues.items()]}))
        result = self.run_preview({"today": list(dues)})
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.out.read_text()
        for cls, text in (("late1", "1 day late"), ("late2", "3 days late"),
                          ("late2", "6 days late"), ("late3", "7 days late")):
            self.assertRegex(page, f'<small class="due {cls}">due [^<]*{text}</small>')

    def test_bad_payload_fails_without_a_page(self):
        result = self.run_preview({"today": [12], "blocks": [{"start": "11:00"}]})
        self.assertEqual(result.returncode, 1)
        self.assertIn("each block needs start and end", result.stderr)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
