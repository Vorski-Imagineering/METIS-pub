import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import daybook
import daybook_files as df

DAY = "2026-11-30"
CFG = {"holder_id": 2324, "inbox_quest_id": 2325, "person_id": 52, "people_journey": "action-people"}


@contextmanager
def fake_session():
    yield "tok"


def action(i, name, **kw):
    return {"id": i, "name": name, "url": f"https://x/{i}", "step_slug": "to-do", "info_fields": {},
            "people": [], "quest_id": None, "quest_name": None, "follow_up_after": None, **kw}


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"DAYBOOK_DIR": self.tmp.name})
        self.env.start()
        self.sess = patch.object(daybook, "metis_session", fake_session)
        self.sess.start()

    def tearDown(self):
        self.sess.stop()
        self.env.stop()
        self.tmp.cleanup()

    def run_cli(self, *args, body=""):
        with patch.object(sys, "argv", ["daybook.py", *args, "--date", DAY]), \
                patch.object(sys, "stdin", io.StringIO(body)):
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                status = daybook.main()
        return status, json.loads(out.getvalue())

    def init(self):
        status, out = self.run_cli("init", body=json.dumps(CFG))
        self.assertEqual(status, 0)
        return out

    def snapshot(self, truncated=False, done=()):
        return {"open": [action(1, "Commit thing", info_fields={"commitment": True}), action(2, "Other"),
                         action(3, "Third")],
                "focus_quest_ids": [], "done_today_ids": list(done), "truncated": truncated}

    def test_missing_config_exits_2_with_setup_hint(self):
        status, out = self.run_cli("propose", "--minutes", "60")
        self.assertEqual(status, 2)
        self.assertIn("daybook-setup", out["error"])

    def test_init_writes_config_and_rules(self):
        self.assertEqual(self.init(), CFG)
        self.assertIn("how-i-choose", df.read_rules())

    def test_propose_logs_proposed_and_passes_truncated(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot(truncated=True)):
            status, out = self.run_cli("propose", "--minutes", "90")
        self.assertEqual(status, 0)
        self.assertTrue(out["truncated"])
        self.assertEqual([i["action_id"] for i in out["today"]], [1, 2])
        self.assertEqual(out["today"][0]["reason"], "commitment")
        self.assertEqual([i["action_id"] for i in out["not_today"]], [3])
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual([e["action_id"] for e in events if e["kind"] == "proposed"], [1, 2])

    def test_commit_plan_logs_chosen_and_dropped_with_reason(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        plan = {"today": [1, 3], "not_today": [2], "reasons": {"2": "blocked on Ana"},
                "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [1, 3]}]}
        status, out = self.run_cli("commit-plan", body=json.dumps(plan))
        self.assertEqual(status, 0)
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual(sorted(e["action_id"] for e in events if e["kind"] == "chosen"), [1, 3])
        dropped = [e for e in events if e["kind"] == "dropped"]
        self.assertEqual([(e["action_id"], e["reason"]) for e in dropped], [(2, "blocked on Ana")])
        text = df.ensure_day(date(2026, 11, 30)).read_text(encoding="utf-8")
        self.assertIn("- [ ] Commit thing (#1) https://x/1", text)
        self.assertIn("- [ ] Third (#3) https://x/3", text)
        self.assertIn("09:00–10:30", text)

    def test_record_maps_todo_to_deferred_event_and_writes_log_line(self):
        self.init()
        with patch.object(daybook.metis_ops, "record", return_value={}) as rec:
            status, out = self.run_cli("record", body=json.dumps({"action_id": 7, "outcome": "todo", "note": "tomorrow"}))
        self.assertEqual(status, 0)
        rec.assert_called_once_with("tok", 7, "todo", "tomorrow", None)
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual(events[-1]["kind"], "deferred")
        self.assertIn("- todo (#7): action, tomorrow", df.ensure_day(date(2026, 11, 30)).read_text(encoding="utf-8"))

    def test_record_done_logs_finished_with_minutes(self):
        self.init()
        with patch.object(daybook.metis_ops, "record", return_value={}):
            self.run_cli("record", body=json.dumps({"action_id": 7, "outcome": "done", "note": "sent",
                                                    "actual_min": 50, "estimate_min": 45}))
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual((events[-1]["kind"], events[-1]["actual_min"], events[-1]["estimate_min"]), ("finished", 50, 45))

    def test_close_reports_metrics_and_planned_not_done(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2], "not_today": [3]}))
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot(done=[1, 9])):
            status, out = self.run_cli("close")
        self.assertEqual(status, 0)
        self.assertEqual([b["action_id"] for b in out["planned_not_done"]], [2])
        self.assertEqual((out["planned_not_done"][0]["name"], out["planned_not_done"][0]["commitment"]),
                         ("Other", False))
        self.assertEqual(out["metrics"]["planned_done"], 1)
        self.assertEqual(out["metrics"]["unplanned_done"], 1)
        self.assertEqual(out["malformed_log_lines"], 0)

    def test_note_energy_logs_level(self):
        status, _ = self.run_cli("note", body=json.dumps({"section": "Energy", "lines": ["- 13:30 low"], "level": 2}))
        self.assertEqual(status, 0)
        events, _ = df.read_events(date(2026, 11, 30))
        self.assertEqual((events[-1]["kind"], events[-1]["level"]), ("energy", 2))

    def test_link_command_links_people_with_step_slug(self):
        self.init()
        with patch.object(daybook.metis_ops, "link_people", return_value={"created": 1, "errors": 0}) as link:
            status, out = self.run_cli("link", body=json.dumps(
                {"action_id": 12, "people": [{"person_id": 9, "step": "waiting-on-them"}]}))
        self.assertEqual(status, 0)
        link.assert_called_once_with("tok", CFG, 12, [{"person_id": 9, "step": "waiting-on-them"}])

    def test_link_command_reports_errors(self):
        self.init()
        with patch.object(daybook.metis_ops, "link_people", side_effect=ValueError("could not link person 9")):
            status, out = self.run_cli("link", body=json.dumps({"action_id": 12, "people": []}))
        self.assertEqual(status, 1)
        self.assertIn("person 9", out["error"])

    def test_commit_plan_rerun_replaces_not_duplicates(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2], "not_today": [3]}))
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 3], "not_today": [2], "reasons": {"2": "later"}}))
        text = df.ensure_day(date(2026, 11, 30)).read_text(encoding="utf-8")
        self.assertEqual(text.count("Commit thing (#1)"), 1)
        self.assertNotIn("- [ ] Other (#2)", text)
        events, _ = df.read_events(date(2026, 11, 30))
        chosen = [e["action_id"] for e in events if e["kind"] == "chosen"]
        self.assertEqual(sorted(chosen), [1, 2, 3])
        self.assertEqual([e["action_id"] for e in events if e["kind"] == "dropped"], [2])

    def test_commit_plan_keeps_ticks_on_rerun(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2]}))
        path = df.ensure_day(date(2026, 11, 30))
        path.write_text(path.read_text(encoding="utf-8").replace("- [ ] Commit thing", "- [x] Commit thing"), encoding="utf-8")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2, 3]}))
        self.assertIn("- [x] Commit thing (#1)", path.read_text(encoding="utf-8"))

    def test_commit_plan_validates_before_writing(self):
        self.init()
        status, out = self.run_cli("commit-plan", body=json.dumps({"today": [1, None]}))
        self.assertEqual(status, 1)
        self.assertFalse((Path(self.tmp.name) / "days" / f"{DAY}.md").exists())

    def test_close_survives_hand_edited_events(self):
        self.init()
        log = Path(self.tmp.name) / "log"
        log.mkdir(parents=True, exist_ok=True)
        (log / f"{DAY}.jsonl").write_text(
            '{"kind":"chosen"}\n{"kind":"chosen","action_id":[1]}\n{"kind":"chosen","action_id":"2"}\n'
            '{"kind":"chosen","action_id":5}\n', encoding="utf-8")
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot(done=[5])):
            status, out = self.run_cli("close")
        self.assertEqual(status, 0)
        self.assertEqual(out["malformed_log_lines"], 3)
        self.assertEqual(out["metrics"]["planned_done"], 1)

    def test_propose_passes_open_total_and_close_uses_done_truncated(self):
        self.init()
        snap = dict(self.snapshot(), open_total=140, open_truncated=True, done_truncated=False, truncated=True)
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("propose", "--minutes", "90")
        self.assertEqual(out["open_total"], 140)
        self.assertTrue(out["truncated"])
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("close")
        self.assertFalse(out["truncated"])

    def test_close_names_promises_and_chases_due(self):
        self.init()
        snap = self.snapshot()
        snap["open"][0]["people"] = [{"id": 9, "name": "Ana", "step_slug": "promised-to-them"}]
        snap["open"].append(action(4, "Mark: venue budget", step_slug="waiting", follow_up_after="2026-11-28",
                                   people=[{"id": 8, "name": "Mark", "step_slug": "waiting-on-them"}]))
        snap["open"].append(action(5, "Later chase", step_slug="waiting", follow_up_after="2026-12-09"))
        self.run_cli("commit-plan", body=json.dumps({"today": [1]}))
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("close")
        promise = out["planned_not_done"][0]
        self.assertEqual((promise["commitment"], promise["promised_to"]), (True, ["Ana"]))
        self.assertEqual([(c["action_id"], c["waiting_on"]) for c in out["chase_due"]], [(4, ["Mark"])])

    def test_replan_keeps_ticks_for_tricky_names_and_added_actions(self):
        self.init()
        snap = self.snapshot()
        snap["open"][1]["name"] = "Reply on issue (#887)"
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            self.run_cli("propose", "--minutes", "90")
        self.run_cli("commit-plan", body=json.dumps({"today": [2, 77], "names": {"77": "Call Ana"}}))
        path = df.ensure_day(date(2026, 11, 30))
        path.write_text(path.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
        self.run_cli("commit-plan", body=json.dumps({"today": [2, 77, 3]}))
        plan = df.section_lines(date(2026, 11, 30), "Plan")
        self.assertEqual(plan[:2], ["- [x] Reply on issue (#887) (#2) https://x/2", "- [x] action (#77)"])
        self.assertTrue(plan[2].startswith("- [ ] Third (#3)"))

    def test_replan_reports_calendar_events_it_replaced(self):
        self.init()
        first = {"today": [1, 2], "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [1], "event_id": "ev1"},
                                             {"start": "11:00", "end": "12:00", "action_ids": [2], "event_id": "ev2"}]}
        _, out = self.run_cli("commit-plan", body=json.dumps(first))
        self.assertEqual(out["replaced_event_ids"], [])
        self.assertIn("· event ev1", "\n".join(df.section_lines(date(2026, 11, 30), "Blocks")))
        again = {"today": [1, 2], "blocks": [first["blocks"][0], {"start": "14:00", "end": "15:00", "action_ids": [2]}]}
        _, out = self.run_cli("commit-plan", body=json.dumps(again))
        self.assertEqual(out["replaced_event_ids"], ["ev2"])
        status, _ = self.run_cli("commit-plan", body=json.dumps(
            {"today": [1], "blocks": [{"start": "9", "end": "10", "event_id": "two words"}]}))
        self.assertEqual(status, 1)

    def test_note_and_event_refuse_bad_input_without_writing(self):
        status, _ = self.run_cli("note", body=json.dumps({"section": "Diary", "lines": "ok day"}))
        self.assertEqual(status, 1)
        self.assertFalse((Path(self.tmp.name) / "days" / f"{DAY}.md").exists())
        status, _ = self.run_cli("note", body=json.dumps({"section": "Energy", "lines": ["x"], "level": "high"}))
        self.assertEqual(status, 1)
        for body in ({"kind": "started"}, {"kind": "day_rating", "level": "4"}, {"kind": "learning", "day": 1}):
            status, _ = self.run_cli("event", body=json.dumps(body))
            self.assertEqual(status, 1, body)
        self.assertEqual(df.read_events(date(2026, 11, 30)), ([], 0))

    def test_rule_replaces_one_learned_file(self):
        self.init()
        status, out = self.run_cli("rule", body=json.dumps({"name": "energy", "text": "# Energy\n\nWork 9–17."}))
        self.assertEqual(status, 0)
        self.assertIn("No pattern recorded yet", out["previous"])
        self.assertEqual(df.read_rules()["energy"], "# Energy\n\nWork 9–17.\n")
        status, _ = self.run_cli("rule", body=json.dumps({"name": "../config", "text": "x"}))
        self.assertEqual(status, 1)

    def test_focus_run_next_record_and_tick(self):
        self.init()
        with patch.object(daybook.metis_ops, "snapshot", return_value=self.snapshot()):
            self.run_cli("propose", "--minutes", "200")
        self.run_cli("commit-plan", body=json.dumps({"today": [1, 2, 3]}))
        _, out = self.run_cli("next")
        self.assertEqual((out["next"]["action_id"], out["next"]["name"], out["left"]), (1, "Commit thing", 3))
        with patch.object(daybook.metis_ops, "record", return_value={}):
            _, rec = self.run_cli("record", body=json.dumps({"action_id": 1, "outcome": "done"}))
            self.assertTrue(rec["ticked"])
            self.run_cli("record", body=json.dumps({"action_id": 2, "outcome": "note", "note": "halfway"}))
            _, out = self.run_cli("next")
            self.assertEqual((out["next"]["action_id"], out["done"], out["left"]), (2, 1, 2))  # a note keeps it next
            _, rec = self.run_cli("record", body=json.dumps({"action_id": 2, "outcome": "waiting", "due": "2026-12-02"}))
            self.assertFalse(rec["ticked"])
        _, out = self.run_cli("next")
        self.assertEqual(out["next"]["action_id"], 3)
        day = date(2026, 11, 30)
        self.assertTrue(df.section_lines(day, "Plan")[0].startswith("- [x] Commit thing (#1)"))
        self.assertEqual(df.section_lines(day, "Log"), ["- done (#1): Commit thing", "- note (#2): Other, halfway",
                                                        "- waiting (#2): Other"])

    def test_next_with_no_plan_says_so(self):
        _, out = self.run_cli("next")
        self.assertEqual((out["planned"], out["next"]), (0, None))

    def test_propose_uses_estimates_from_time_rule(self):
        self.init()
        self.run_cli("rule", body=json.dumps({"name": "time", "text": "# Time\n\n30 minutes per action, 5 minutes per chase."}))
        snap = self.snapshot()
        snap["open"].append(action(4, "Chase Mark", step_slug="waiting", follow_up_after=DAY))
        with patch.object(daybook.metis_ops, "snapshot", return_value=snap):
            _, out = self.run_cli("propose", "--minutes", "300")
        self.assertEqual(out["estimates"], {"action_min": 30, "chase_min": 5, "defaulted": []})
        est = {i["action_id"]: i["estimate_min"] for i in out["today"]}
        self.assertEqual((est[1], est[4]), (30, 5))

    def test_estimates_fall_back_per_value(self):
        self.assertEqual(df.estimates({"time": "Calls take 20 minutes per chase."}),
                         {"action_min": 45, "chase_min": 20, "defaulted": ["action"]})
        self.assertEqual(df.estimates({})["defaulted"], ["action", "chase"])
        self.assertEqual(df.estimates({"time": df.DEFAULT_RULES["time"]})["defaulted"], [])

    def test_bad_stdin_json_exits_1(self):
        self.init()
        status, out = self.run_cli("capture", body="{not json")
        self.assertEqual(status, 1)
        self.assertIn("error", out)


if __name__ == "__main__":
    unittest.main()
